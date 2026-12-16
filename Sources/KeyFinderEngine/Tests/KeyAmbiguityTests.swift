import Foundation
import Testing
@testable import KeyFinderEngine

@Suite("Key ambiguity")
struct KeyAmbiguityTests {
    @Test("Scale notes for natural major and minor")
    func scales() {
        #expect(KeyAmbiguity.scaleNotes(.cMajor) == [0, 2, 4, 5, 7, 9, 11])
        #expect(KeyAmbiguity.scaleNotes(.cMinor) == [0, 2, 3, 5, 7, 8, 10])
        #expect(KeyAmbiguity.scaleNotes(.gMinor) == [7, 9, 10, 0, 2, 3, 5].sorted())
    }

    @Test("C minor vs G minor is decided by G# (A-flat) against A")
    func fifthPair() {
        let notes = KeyAmbiguity.decidingNotes(.cMinor, .gMinor, profile: [Double](repeating: 0.5, count: 12))
        #expect(notes.map(\.pitchClass) == [8, 9])
        #expect(notes.map(\.favours) == [.cMinor, .gMinor])
        #expect(notes.map(\.name) == ["G#", "A"])
    }

    @Test("Relative keys share every note")
    func relativePair() {
        #expect(KeyAmbiguity.decidingNotes(.cMinor, .dSharpMajor, profile: [Double](repeating: 1, count: 12)).isEmpty)
    }

    @Test("Deciding-note strength comes from the pitch profile")
    func strength() {
        var profile = [Double](repeating: 0.9, count: 12)
        profile[8] = 0.1
        profile[9] = 0.6
        let notes = KeyAmbiguity.decidingNotes(.cMinor, .gMinor, profile: profile)
        #expect(notes.map(\.strength) == [0.1, 0.6])
    }

    @Test("Not sure below the frozen #0026 threshold only")
    func threshold() {
        #expect(KeyAmbiguity.threshold == 0.08)
        let make = { (margin: Double) in
            KeyAmbiguity(runnerUp: .gMinor, margin: margin, decidingNotes: [])
        }
        #expect(make(0.079).isNotSure)
        #expect(!make(0.08).isNotSure)
    }

    @Test("Ranked pair returns best, runner-up and margin; first index wins ties")
    func rankedPair() {
        var p = [Double](repeating: 0, count: 24)
        p[12] = 0.5 // C minor
        p[19] = 0.45 // G minor
        let (best, second, margin) = KeyDetector.rankedPair(p)
        #expect(best == .cMinor && second == .gMinor)
        #expect(abs(margin - 0.05) < 1e-12)
        let tie = KeyDetector.rankedPair([Double](repeating: 1.0 / 24, count: 24))
        #expect(tie.0 == .cMajor && tie.1 == .cSharpMajor && tie.2 == 0)
    }

    @Test("Pitch profile maps quarter-tone bands to pitch classes, min-max scaled")
    func profile() {
        // One frame; only the band for A (MIDI 33 + 0, pitch class 9) and C (MIDI 36, band 6) carry energy.
        var bands = [Float](repeating: 0, count: FrameKeyModel.bins)
        bands[0] = 4
        bands[6] = 2
        let profile = KeyAmbiguity.pitchProfile(values: bands, frames: 1)
        #expect(profile[9] == 1)
        #expect(profile[0] == 0.5)
        #expect(profile[4] == 0)
    }

    @Test("Summary names both keys and the deciding notes")
    func summary() {
        let a = KeyAmbiguity(runnerUp: .gMinor, margin: 0.02, decidingNotes: [
            .init(pitchClass: 8, favours: .cMinor, strength: 0.1),
            .init(pitchClass: 9, favours: .gMinor, strength: 0.2),
        ])
        #expect(a.summary(for: .cMinor) == "Not sure: C minor (maybe G minor). G# (C minor) and A (G minor) are both faint.")
        let relative = KeyAmbiguity(runnerUp: .dSharpMajor, margin: 0.02, decidingNotes: [])
        #expect(relative.summary(for: .cMinor)
            == "Not sure: C minor (maybe D# major). They use the same notes, so the home note decides.")
    }
}

@Suite("Track summary not-sure note")
struct TrackSummaryNotSureTests {
    private func result(_ ambiguity: KeyAmbiguity?) -> AudioProcessor.AnalysisResult {
        AudioProcessor.AnalysisResult(key: .cMinor, bpm: 90, fileName: "a.wav", confidence: 0.02, keyChanges: [],
                                      duration: 120, energy: .medium, beatGrid: nil, keyAmbiguity: ambiguity)
    }

    @Test("Set only when the call is not sure")
    func notSureOnly() {
        let unsure = KeyAmbiguity(runnerUp: .gMinor, margin: 0.02, decidingNotes: [])
        let sure = KeyAmbiguity(runnerUp: .gMinor, margin: 0.5, decidingNotes: [])
        #expect(TrackSummary(result: result(unsure), path: "/a.wav").keyNotSure?.hasPrefix("Not sure: C minor (maybe G minor)") == true)
        #expect(TrackSummary(result: result(sure), path: "/a.wav").keyNotSure == nil)
        #expect(TrackSummary(result: result(nil), path: "/a.wav").keyNotSure == nil)
    }

    @Test("Summaries saved before 3.4 still decode")
    func oldJSON() throws {
        let json = #"{"path":"/a.wav","fileName":"a.wav","key":"C Minor","camelot":"5A","bpm":90,"confidence":0.5,"energy":"Medium","energyRank":1,"duration":120,"keyChanges":[]}"#
        let summary = try JSONDecoder().decode(TrackSummary.self, from: Data(json.utf8))
        #expect(summary.keyNotSure == nil)
    }
}
