#pragma once

#include "AnalysisCancellation.h"

#include <array>
#include <optional>
#include <vector>

// C++ port of FrameKeyModel.swift (#0021 T144cP x5, shipped in the app by #0022): quarter-tone frame
// spectra into a key-equivariant 5-frame convolution, averaged over time, five seeds summed in
// log-probability. Uses Accelerate exactly as the Swift code does so both builds read the same key.
namespace FrameKeyModel
{
    constexpr double sampleRate = 22050.0;
    constexpr int frameSize = 8192;

    // Summed log-probabilities over the seeds for the first 180 s, majors C..B then minors C..B.
    // Nothing when the rate is not 22,050 Hz, the audio is shorter than one frame, or analysis is cancelled.
    std::optional<std::array<double, 24>> ensembleScores (const std::vector<float>& samples, double rate,
                                                          const AnalysisCancellation& cancelled = {});

    // Geometric-mean ensemble probabilities from summed log-probabilities.
    std::array<double, 24> probabilities (const std::array<double, 24>& summed);
}
