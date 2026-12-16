import Accelerate
import Foundation

/// #0021 T144cP x5: quarter-tone frame spectra into a key-equivariant 5-frame convolution, averaged over
/// time, five seeds summed in log-probability. Mirrors tools/key-model/frontend_0020.py and train_0020.py.
enum FrameKeyModel {
    static let sampleRate = 22050.0
    static let frameSize = 8192
    static let hop = 2048
    static let bins = 144
    static let lowestNote = 33.0
    static let binsPerSemitone = 2
    /// Training and evaluation saw the first 180 s (ffmpeg -t 180).
    static let maxSeconds = 180.0
    static let context = 5
    static let hidden = 48
    private static let log2n = vDSP_Length(13)

    struct Seed {
        /// [context * bins] x [12 * hidden], row-major; column tonic * hidden + unit holds the shifted conv kernel.
        let shifted: [Float]
        let hiddenBias: [Float]
        let outputWeights: [Float] // [2][hidden]
        let outputBias: [Float]    // [2]
    }

    static let seeds: [Seed] = decodeSeeds()

    private static func decodeSeeds() -> [Seed] {
        guard let data = Data(base64Encoded: FrameKeyModelWeights.base64),
              data.count == FrameKeyModelWeights.floatCount * 4 else {
            preconditionFailure("FrameKeyModelWeights is corrupt; regenerate with tools/key-model/export_0022.py")
        }
        let floats: [Float] = data.withUnsafeBytes { raw in
            (0..<FrameKeyModelWeights.floatCount).map {
                Float(bitPattern: UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: $0 * 4, as: UInt32.self)))
            }
        }
        let convCount = hidden * bins * context
        let perSeed = convCount + hidden + 2 * hidden + 2
        precondition(floats.count == perSeed * FrameKeyModelWeights.seeds, "Unexpected weight layout")
        return (0..<FrameKeyModelWeights.seeds).map { seed in
            let base = seed * perSeed
            let conv = Array(floats[base..<(base + convCount)]) // [hidden][bins][context]
            let columns = 12 * hidden
            var shifted = [Float](repeating: 0, count: context * bins * columns)
            for tonic in 0..<12 {
                let shift = tonic * binsPerSemitone
                for unit in 0..<hidden {
                    for bin in shift..<bins {
                        for tap in 0..<context {
                            shifted[(tap * bins + bin) * columns + tonic * hidden + unit] =
                                conv[(unit * bins + bin - shift) * context + tap]
                        }
                    }
                }
            }
            var offset = base + convCount
            let hiddenBias = Array(floats[offset..<(offset + hidden)]); offset += hidden
            let outputWeights = Array(floats[offset..<(offset + 2 * hidden)]); offset += 2 * hidden
            return Seed(shifted: shifted, hiddenBias: hiddenBias, outputWeights: outputWeights,
                        outputBias: Array(floats[offset..<(offset + 2)]))
        }
    }

    /// Triangular quarter-tone filters over the rfft bins: (first bin, weights) per band, rows sum to 1.
    static let filterbank: [(Int, [Float])] = {
        let step = 1.0 / Double(binsPerSemitone)
        let freqs = (0...(frameSize / 2)).map { Double($0) * sampleRate / Double(frameSize) }
        let midi = freqs.map { 69 + 12 * log2(max($0, 1e-6) / 440) }
        return (0..<bins).map { band in
            let centre = lowestNote + step * Double(band)
            let weights = midi.map { max(0, 1 - abs($0 - centre) / step) }
            let first = weights.firstIndex { $0 > 0 } ?? 0
            let last = weights.lastIndex { $0 > 0 } ?? 0
            let total = max(weights.reduce(0, +), 1e-9)
            return (first, weights[first...last].map { Float($0 / total) })
        }
    }()

    private static let window: [Float] = (0..<frameSize).map {
        Float(0.5 - 0.5 * cos(2 * Double.pi * Double($0) / Double(frameSize - 1))) // numpy.hanning
    }

    /// log1p(1000 * band / max band) per frame, [frames][bins] flattened; nil when no frame fits.
    static func spectra(_ samples: [Float]) throws -> (values: [Float], frames: Int)? {
        let count = min(samples.count, Int(sampleRate * maxSeconds))
        guard count >= frameSize else { return nil }
        let frames = 1 + (count - frameSize) / hop
        guard let setup = vDSP_create_fftsetup(log2n, FFTRadix(kFFTRadix2)) else { return nil }
        defer { vDSP_destroy_fftsetup(setup) }
        let half = frameSize / 2
        var real = [Float](repeating: 0, count: half), imag = [Float](repeating: 0, count: half)
        var windowed = [Float](repeating: 0, count: frameSize)
        var magnitude = [Float](repeating: 0, count: half + 1)
        var bands = [Float](repeating: 0, count: frames * bins)
        for frame in 0..<frames {
            if frame % 256 == 0 { try Task.checkCancellation() }
            samples.withUnsafeBufferPointer { source in
                vDSP_vmul(source.baseAddress! + frame * hop, 1, window, 1, &windowed, 1, vDSP_Length(frameSize))
            }
            real.withUnsafeMutableBufferPointer { r in
                imag.withUnsafeMutableBufferPointer { i in
                    var split = DSPSplitComplex(realp: r.baseAddress!, imagp: i.baseAddress!)
                    windowed.withUnsafeBytes {
                        vDSP_ctoz($0.bindMemory(to: DSPComplex.self).baseAddress!, 2, &split, 1, vDSP_Length(half))
                    }
                    vDSP_fft_zrip(setup, &split, 1, log2n, FFTDirection(FFT_FORWARD))
                }
            }
            // zrip packs DC and Nyquist into element 0; its uniform factor of 2 cancels in the normalization.
            magnitude[0] = abs(real[0])
            magnitude[half] = abs(imag[0])
            for k in 1..<half { magnitude[k] = (real[k] * real[k] + imag[k] * imag[k]).squareRoot() }
            for (band, (first, weights)) in filterbank.enumerated() {
                var sum: Float = 0
                for (offset, weight) in weights.enumerated() { sum += weight * magnitude[first + offset] }
                bands[frame * bins + band] = sum
            }
        }
        let peak = max(bands.max() ?? 0, 1e-9)
        return (bands.map { log1p(1000 * $0 / peak) }, frames)
    }

    /// Mean ReLU hidden activation per (tonic, unit) over frames [from, to) for one seed.
    private static func pooledHidden(_ seed: Seed, input: [Float], frames: Int, ranges: [Range<Int>]) -> [[Float]] {
        let columns = 12 * hidden, width = context * bins, pad = context / 2
        var unfolded = [Float](repeating: 0, count: frames * width) // im2col with zero time padding
        for t in 0..<frames {
            for tap in 0..<context {
                let source = t + tap - pad
                guard (0..<frames).contains(source) else { continue }
                for bin in 0..<bins { unfolded[t * width + tap * bins + bin] = input[source * bins + bin] }
            }
        }
        var activations = [Float](repeating: 0, count: frames * columns)
        vDSP_mmul(unfolded, 1, seed.shifted, 1, &activations, 1,
                  vDSP_Length(frames), vDSP_Length(columns), vDSP_Length(width))
        return ranges.map { range in
            var pooled = [Float](repeating: 0, count: columns)
            for t in range {
                for column in 0..<columns {
                    pooled[column] += max(0, activations[t * columns + column] + seed.hiddenBias[column % hidden])
                }
            }
            return pooled.map { $0 / Float(max(1, range.count)) }
        }
    }

    private static func logSoftmax(_ seed: Seed, pooled: [Float]) -> [Double] {
        var logits = [Double](repeating: 0, count: 24)
        for tonic in 0..<12 {
            for mode in 0..<2 {
                var sum = Double(seed.outputBias[mode])
                for unit in 0..<hidden {
                    sum += Double(seed.outputWeights[mode * hidden + unit]) * Double(pooled[tonic * hidden + unit])
                }
                logits[mode * 12 + tonic] = sum
            }
        }
        let top = logits.max() ?? 0
        let norm = top + log(logits.reduce(0) { $0 + exp($1 - top) })
        return logits.map { $0 - norm }
    }

    /// Summed log-probabilities (ordered like MusicalKey.allCases) for each frame range.
    static func ensembleScores(input: [Float], frames: Int, ranges: [Range<Int>]) -> [[Double]] {
        var totals = [[Double]](repeating: [Double](repeating: 0, count: 24), count: ranges.count)
        for seed in seeds {
            for (index, pooled) in pooledHidden(seed, input: input, frames: frames, ranges: ranges).enumerated() {
                totals[index] = zip(totals[index], logSoftmax(seed, pooled: pooled)).map(+)
            }
        }
        return totals
    }

    /// Geometric-mean ensemble probabilities from summed log-probabilities.
    static func probabilities(_ summed: [Double]) -> [Double] {
        let mean = summed.map { $0 / Double(seeds.count) }
        let top = mean.max() ?? 0
        let exps = mean.map { exp($0 - top) }
        let total = exps.reduce(0, +)
        return exps.map { $0 / total }
    }
}

extension KeyDetector {
    /// Nil when the audio is not at 22,050 Hz or is shorter than one analysis frame; the caller falls back to M.
    func frameModelDetection(audioSamples: [Float], sampleRate: Double) throws
        -> (MusicalKey, Double, [(TimeInterval, MusicalKey, Double)], KeyAmbiguity)? {
        guard sampleRate == FrameKeyModel.sampleRate,
              let (input, frames) = try FrameKeyModel.spectra(audioSamples) else { return nil }
        // Key changes reuse the detector's 30 s windows, restricted to the analysed first 180 s.
        let windowFrames = max(1, Int(30 * FrameKeyModel.sampleRate) / FrameKeyModel.hop)
        let windowCount = frames <= windowFrames ? 1 : 5
        let windows: [Range<Int>] = (0..<windowCount).map { index in
            let start = windowCount == 1 ? 0 : (frames - windowFrames) * index / (windowCount - 1)
            return start..<min(frames, start + windowFrames)
        }
        try Task.checkCancellation()
        let scores = FrameKeyModel.ensembleScores(input: input, frames: frames, ranges: [0..<frames] + windows)
        let (key, runnerUp, confidence) = Self.rankedPair(FrameKeyModel.probabilities(scores[0]))
        let profile = KeyAmbiguity.pitchProfile(values: input, frames: frames)
        let ambiguity = KeyAmbiguity(runnerUp: runnerUp, margin: confidence,
                                     decidingNotes: KeyAmbiguity.decidingNotes(key, runnerUp, profile: profile))
        var changes: [(TimeInterval, MusicalKey, Double)] = []
        for (window, summed) in zip(windows, scores.dropFirst()) {
            let (winner, certainty) = Self.ranked(FrameKeyModel.probabilities(summed))
            if changes.last?.1 != winner {
                changes.append((Double(window.lowerBound * FrameKeyModel.hop) / FrameKeyModel.sampleRate, winner, certainty))
            }
        }
        return (key, confidence, changes, ambiguity)
    }
}
