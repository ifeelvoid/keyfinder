#pragma once

#include "AnalysisCancellation.h"

#include <array>
#include <optional>
#include <string>
#include <tuple>
#include <vector>

// C++ port of the desktop engine's KeyDetector.swift (learned50 profiles, five 30-second
// segments, peak-picked tuned chroma, soft voting). Input must already be mono at
// AnalysisAudio::analysisRate; the app analyzes at the same rate.
class KeyDetector
{
public:
    // Template set (EDM = learned50, Trap / Hip-Hop = catalog-fitted, #0010) and method.
    enum class Style { trapHipHop, edm };
    enum class Method { templates, model, frame };

    explicit KeyDetector (Style styleToUse = Style::edm, Method methodToUse = Method::templates)
        : style (styleToUse), method (methodToUse) {}

    // Configuration adopted per style (mirrors KeyModel.swift): #0010 rejected catalog-fitted trap templates
    // (fallback learned50); #0022 adopted the T144cP frame model for both styles, falling back to M then templates.
    static Method adoptedMethod (Style) { return Method::frame; }
    static Style adoptedTemplates (Style) { return Style::edm; }
    static KeyDetector configured (Style styleToUse)
    {
        return KeyDetector (adoptedTemplates (styleToUse), adoptedMethod (styleToUse));
    }
    static constexpr const char* styleId (Style s) { return s == Style::edm ? "edm" : "trapHipHop"; }
    static constexpr const char* styleDisplayName (Style s) { return s == Style::edm ? "EDM" : "Trap / Hip-Hop"; }
    static constexpr Style defaultStyle = Style::trapHipHop;

    static constexpr int pitchFeatureLowestNote = 33;
    static constexpr int pitchFeatureBins = 72;
    struct KeyResult
    {
        std::string fullName;
        std::string shortName;
        std::string camelot;
        double confidence = 0.0; // separation/agreement heuristic, not an accuracy probability
        std::array<double, 12> pitchEnergy {}; // C..B, RMS-weighted segment chroma, peak = 1 (as in the app)
        // #0026, frame model only: runner-up key and the "not sure" flag (margin below notSureThreshold).
        std::string runnerUpFullName, runnerUpShortName;
        bool notSure = false;
    };

    // Mirrors KeyAmbiguity.threshold in the app; fixed on exposed sets (#0026 ledger).
    static constexpr double notSureThreshold = 0.08;

    // Returns nothing when the audio is too short, silent or non-finite.
    std::optional<KeyResult> detectKey (const std::vector<float>& audioSamples, double sampleRate, const AnalysisCancellation& cancelled = {}) const;

private:
    struct Peak
    {
        double pitch;     // fractional MIDI pitch
        double magnitude;
    };

    struct Score
    {
        int key;          // 0-11 major C..B, 12-23 minor C..B
        double value;
    };

    struct ToneEvidence
    {
        std::array<double, 12> chroma {};
        std::array<double, pitchFeatureBins> pitch {}; // normalized semitone evidence, MIDI 33..104
    };

    ToneEvidence chromagram (const std::vector<float>& samples, double sampleRate, const AnalysisCancellation& cancelled = {}) const;
    std::vector<Score> rankKeys (const std::array<double, 12>& chroma) const;
    static KeyResult describe (int key, double confidence);
    // Mirrors KeyModel.swift: 24 probabilities (majors then minors) from averaged semitone evidence.
    static std::array<double, 24> modelProbabilities (const std::vector<std::array<double, pitchFeatureBins>>& pitches);
    static std::pair<int, double> rankedModel (const std::array<double, 24>& probabilities);
    // Best key, runner-up and their margin; first index wins ties (KeyDetector.rankedPair in Swift).
    static std::tuple<int, int, double> rankedPair (const std::array<double, 24>& probabilities);

    Style style;
    Method method;

public:
    Style getStyle() const { return style; }
    Method getMethod() const { return method; }
};
