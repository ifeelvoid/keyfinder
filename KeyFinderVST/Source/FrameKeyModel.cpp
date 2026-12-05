#include "FrameKeyModel.h"
#include "FrameKeyModelWeights.h"

#include <Accelerate/Accelerate.h>
#include <algorithm>
#include <cmath>
#include <utility>

namespace
{
    constexpr int hop = 2048;
    constexpr int bins = 144;
    constexpr double lowestNote = 33.0;
    constexpr int binsPerSemitone = 2;
    constexpr double maxSeconds = 180.0; // training and evaluation saw the first 180 s (ffmpeg -t 180)
    constexpr int context = 5;
    constexpr int hidden = 48;
    constexpr int columns = 12 * hidden;
    constexpr int width = context * bins;
    constexpr vDSP_Length log2n = 13;
    static_assert ((1 << log2n) == FrameKeyModel::frameSize);

    struct Seed
    {
        std::vector<float> shifted; // [width] x [columns]; column tonic * hidden + unit holds the shifted kernel
        std::vector<float> hiddenBias, outputWeights, outputBias;
    };

    std::vector<Seed> buildSeeds()
    {
        constexpr int convCount = hidden * bins * context;
        constexpr int perSeed = convCount + hidden + 2 * hidden + 2;
        static_assert (perSeed * FrameKeyModelWeights::seeds == FrameKeyModelWeights::floatCount, "Unexpected weight layout");
        std::vector<Seed> seeds;
        for (int seed = 0; seed < FrameKeyModelWeights::seeds; ++seed)
        {
            const float* conv = FrameKeyModelWeights::values + seed * perSeed; // [hidden][bins][context]
            Seed result;
            result.shifted.assign (size_t (width * columns), 0.0f);
            for (int tonic = 0; tonic < 12; ++tonic)
            {
                const int shift = tonic * binsPerSemitone;
                for (int unit = 0; unit < hidden; ++unit)
                    for (int bin = shift; bin < bins; ++bin)
                        for (int tap = 0; tap < context; ++tap)
                            result.shifted[size_t ((tap * bins + bin) * columns + tonic * hidden + unit)] =
                                conv[(unit * bins + bin - shift) * context + tap];
            }
            const float* rest = conv + convCount;
            result.hiddenBias.assign (rest, rest + hidden);
            result.outputWeights.assign (rest + hidden, rest + 3 * hidden);
            result.outputBias.assign (rest + 3 * hidden, rest + 3 * hidden + 2);
            seeds.push_back (std::move (result));
        }
        return seeds;
    }

    const std::vector<Seed>& seeds()
    {
        static const std::vector<Seed> built = buildSeeds();
        return built;
    }

    struct Band
    {
        int first;
        std::vector<float> weights;
    };

    // Triangular quarter-tone filters over the rfft bins; each row sums to 1.
    std::vector<Band> buildFilterbank()
    {
        constexpr int rfftBins = FrameKeyModel::frameSize / 2 + 1;
        const double step = 1.0 / binsPerSemitone;
        std::vector<double> midi (rfftBins);
        for (int k = 0; k < rfftBins; ++k)
            midi[size_t (k)] = 69 + 12 * std::log2 (std::max (k * FrameKeyModel::sampleRate / FrameKeyModel::frameSize, 1e-6) / 440);
        std::vector<Band> bands;
        for (int band = 0; band < bins; ++band)
        {
            const double centre = lowestNote + step * band;
            std::vector<double> weights (rfftBins);
            for (int k = 0; k < rfftBins; ++k)
                weights[size_t (k)] = std::max (0.0, 1 - std::abs (midi[size_t (k)] - centre) / step);
            int first = 0, last = 0;
            for (int k = 0; k < rfftBins; ++k)
                if (weights[size_t (k)] > 0) { first = k; break; }
            for (int k = rfftBins - 1; k >= 0; --k)
                if (weights[size_t (k)] > 0) { last = k; break; }
            double total = 0;
            for (const double w : weights)
                total += w;
            total = std::max (total, 1e-9);
            Band result { first, {} };
            for (int k = first; k <= last; ++k)
                result.weights.push_back (float (weights[size_t (k)] / total));
            bands.push_back (std::move (result));
        }
        return bands;
    }

    const std::vector<Band>& filterbank()
    {
        static const std::vector<Band> built = buildFilterbank();
        return built;
    }

    const std::vector<float>& window()
    {
        static const std::vector<float> built = []
        {
            std::vector<float> w (FrameKeyModel::frameSize);
            for (int n = 0; n < FrameKeyModel::frameSize; ++n) // numpy.hanning (symmetric)
                w[size_t (n)] = float (0.5 - 0.5 * std::cos (2 * M_PI * n / double (FrameKeyModel::frameSize - 1)));
            return w;
        }();
        return built;
    }

    struct ScopedFFT
    {
        ScopedFFT() : setup (vDSP_create_fftsetup (log2n, FFTRadix (kFFTRadix2))) {}
        ~ScopedFFT() { if (setup != nullptr) vDSP_destroy_fftsetup (setup); }
        ScopedFFT (const ScopedFFT&) = delete;
        ScopedFFT& operator= (const ScopedFFT&) = delete;
        ::FFTSetup setup;
    };

    // log1p(1000 * band / max band) per frame, [frames][bins]; empty when no frame fits or on cancel.
    std::vector<float> spectra (const std::vector<float>& samples, const AnalysisCancellation& cancelled, int& frames)
    {
        constexpr int frameSize = FrameKeyModel::frameSize, half = frameSize / 2;
        const int count = int (std::min (samples.size(), size_t (FrameKeyModel::sampleRate * maxSeconds)));
        frames = 0;
        if (count < frameSize)
            return {};
        const ScopedFFT fft;
        if (fft.setup == nullptr)
            return {};
        frames = 1 + (count - frameSize) / hop;
        std::vector<float> real (half), imag (half), windowed (frameSize), magnitude (half + 1);
        std::vector<float> bands (size_t (frames * bins));
        const auto& win = window();
        const auto& filters = filterbank();
        for (int frame = 0; frame < frames; ++frame)
        {
            if (frame % 256 == 0 && cancelled)
                return {};
            vDSP_vmul (samples.data() + frame * hop, 1, win.data(), 1, windowed.data(), 1, vDSP_Length (frameSize));
            DSPSplitComplex split { real.data(), imag.data() };
            vDSP_ctoz (reinterpret_cast<const DSPComplex*> (windowed.data()), 2, &split, 1, vDSP_Length (half));
            vDSP_fft_zrip (fft.setup, &split, 1, log2n, FFTDirection (FFT_FORWARD));
            // zrip packs DC and Nyquist into element 0; its uniform factor of 2 cancels in the normalization.
            magnitude[0] = std::abs (real[0]);
            magnitude[size_t (half)] = std::abs (imag[0]);
            for (int k = 1; k < half; ++k)
                magnitude[size_t (k)] = std::sqrt (real[size_t (k)] * real[size_t (k)] + imag[size_t (k)] * imag[size_t (k)]);
            for (int band = 0; band < bins; ++band)
            {
                const auto& filter = filters[size_t (band)];
                float sum = 0;
                for (size_t offset = 0; offset < filter.weights.size(); ++offset)
                    sum += filter.weights[offset] * magnitude[size_t (filter.first) + offset];
                bands[size_t (frame * bins + band)] = sum;
            }
        }
        const float peak = std::max (*std::max_element (bands.begin(), bands.end()), 1e-9f);
        for (auto& value : bands)
            value = std::log1p (1000 * value / peak);
        return bands;
    }

    // Mean ReLU hidden activation per (tonic, unit) over all frames for one seed.
    std::vector<float> pooledHidden (const Seed& seed, const std::vector<float>& unfolded, int frames, std::vector<float>& activations)
    {
        vDSP_mmul (unfolded.data(), 1, seed.shifted.data(), 1, activations.data(), 1,
                   vDSP_Length (frames), vDSP_Length (columns), vDSP_Length (width));
        std::vector<float> pooled (columns, 0.0f);
        for (int t = 0; t < frames; ++t)
            for (int column = 0; column < columns; ++column)
                pooled[size_t (column)] += std::max (0.0f, activations[size_t (t * columns + column)] + seed.hiddenBias[size_t (column % hidden)]);
        for (auto& value : pooled)
            value /= float (std::max (1, frames));
        return pooled;
    }

    std::array<double, 24> logSoftmax (const Seed& seed, const std::vector<float>& pooled)
    {
        std::array<double, 24> logits {};
        for (int tonic = 0; tonic < 12; ++tonic)
            for (int mode = 0; mode < 2; ++mode)
            {
                double sum = double (seed.outputBias[size_t (mode)]);
                for (int unit = 0; unit < hidden; ++unit)
                    sum += double (seed.outputWeights[size_t (mode * hidden + unit)]) * double (pooled[size_t (tonic * hidden + unit)]);
                logits[size_t (mode * 12 + tonic)] = sum;
            }
        const double top = *std::max_element (logits.begin(), logits.end());
        double total = 0;
        for (const double logit : logits)
            total += std::exp (logit - top);
        const double norm = top + std::log (total);
        for (auto& logit : logits)
            logit -= norm;
        return logits;
    }
}

std::optional<std::array<double, 24>> FrameKeyModel::ensembleScores (const std::vector<float>& samples, double rate,
                                                                     const AnalysisCancellation& cancelled)
{
    if (std::abs (rate - sampleRate) > 1e-9 || cancelled) // the trained front end is fixed at 22,050 Hz
        return std::nullopt;
    int frames = 0;
    const auto input = spectra (samples, cancelled, frames);
    if (input.empty() || cancelled)
        return std::nullopt;
    // im2col with zero time padding, shared by every seed.
    constexpr int pad = context / 2;
    std::vector<float> unfolded (size_t (frames * width), 0.0f);
    for (int t = 0; t < frames; ++t)
        for (int tap = 0; tap < context; ++tap)
        {
            const int source = t + tap - pad;
            if (source < 0 || source >= frames)
                continue;
            std::copy_n (input.begin() + source * bins, bins, unfolded.begin() + t * width + tap * bins);
        }
    std::vector<float> activations (size_t (frames * columns));
    std::array<double, 24> totals {};
    for (const auto& seed : seeds())
    {
        if (cancelled)
            return std::nullopt;
        const auto scores = logSoftmax (seed, pooledHidden (seed, unfolded, frames, activations));
        for (size_t i = 0; i < 24; ++i)
            totals[i] += scores[i];
    }
    return totals;
}

std::array<double, 24> FrameKeyModel::probabilities (const std::array<double, 24>& summed)
{
    std::array<double, 24> result {};
    double top = -INFINITY;
    for (size_t i = 0; i < 24; ++i)
        top = std::max (top, result[i] = summed[i] / double (FrameKeyModelWeights::seeds));
    double total = 0;
    for (auto& value : result)
        total += (value = std::exp (value - top));
    for (auto& value : result)
        value /= total;
    return result;
}
