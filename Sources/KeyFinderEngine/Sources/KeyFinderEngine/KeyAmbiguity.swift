import Foundation

/// #0026: the runner-up key and the notes that separate it from the main key.
/// The threshold was fixed on exposed sets only (docs/briefs/0026-key-not-sure-mode/ledger.md).
public struct KeyAmbiguity: Equatable, Sendable {
    public typealias Key = KeyDetector.MusicalKey

    public struct DecidingNote: Equatable, Sendable {
        public let pitchClass: Int
        public let favours: Key
        /// 0 = the weakest pitch class in the audio, 1 = the strongest.
        public let strength: Double

        public init(pitchClass: Int, favours: Key, strength: Double) {
            self.pitchClass = pitchClass; self.favours = favours; self.strength = strength
        }

        public var name: String { KeyAmbiguity.noteNames[pitchClass] }
    }

    /// Probability margin (best − runner-up) below which a call is "not sure". Only valid for the frame model.
    public static let threshold = 0.08
    static let noteNames = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    private static let faint = 0.35, clear = 0.6

    public let runnerUp: Key
    public let margin: Double
    public let decidingNotes: [DecidingNote]

    public init(runnerUp: Key, margin: Double, decidingNotes: [DecidingNote]) {
        self.runnerUp = runnerUp; self.margin = margin; self.decidingNotes = decidingNotes
    }

    public var isNotSure: Bool { margin < Self.threshold }

    static func tonic(_ key: Key) -> Int { Key.allCases.firstIndex(of: key)! % 12 }
    static func isMinor(_ key: Key) -> Bool { Key.allCases.firstIndex(of: key)! >= 12 }

    /// Natural major or natural minor scale, as sorted pitch classes (C = 0).
    static func scaleNotes(_ key: Key) -> [Int] {
        let steps = isMinor(key) ? [0, 2, 3, 5, 7, 8, 10] : [0, 2, 4, 5, 7, 9, 11]
        return steps.map { (tonic(key) + $0) % 12 }.sorted()
    }

    /// Notes in one scale but not the other, main key's first, each with its strength in `profile`.
    static func decidingNotes(_ key: Key, _ runnerUp: Key, profile: [Double]) -> [DecidingNote] {
        let mine = Set(scaleNotes(key)), theirs = Set(scaleNotes(runnerUp))
        let only = { (notes: Set<Int>, favours: Key) in
            notes.sorted().map { DecidingNote(pitchClass: $0, favours: favours, strength: profile[$0]) }
        }
        return only(mine.subtracting(theirs), key) + only(theirs.subtracting(mine), runnerUp)
    }

    /// Mean of the semitone-centred frame-model bands per pitch class, scaled to 0...1.
    static func pitchProfile(values: [Float], frames: Int) -> [Double] {
        var sums = [Double](repeating: 0, count: 12)
        let bins = FrameKeyModel.bins, step = FrameKeyModel.binsPerSemitone
        for frame in 0..<frames {
            for band in stride(from: 0, to: bins, by: step) {
                let pitchClass = (Int(FrameKeyModel.lowestNote) + band / step) % 12
                sums[pitchClass] += Double(values[frame * bins + band])
            }
        }
        let low = sums.min() ?? 0, high = sums.max() ?? 0
        guard high > low else { return [Double](repeating: 0, count: 12) }
        return sums.map { ($0 - low) / (high - low) }
    }

    static func displayName(_ key: Key) -> String {
        "\(noteNames[tonic(key)]) \(isMinor(key) ? "minor" : "major")"
    }

    private static func describe(_ strength: Double) -> String {
        strength < faint ? "faint" : strength < clear ? "weak" : "clear"
    }

    /// For the UI and AI answers, e.g. "Not sure: C minor (maybe G minor). G# (C minor) and A (G minor) are both faint."
    public func summary(for key: Key) -> String {
        // #0026: GTZAN showed the right key is among the two only 67% of the time, so no "X or Y".
        let pair = "Not sure: \(Self.displayName(key)) (maybe \(Self.displayName(runnerUp)))."
        guard !decidingNotes.isEmpty else { return pair + " They use the same notes, so the home note decides." }
        let sides = [key, runnerUp].map { side in
            let notes = decidingNotes.filter { $0.favours == side }
            let names = notes.map(\.name).joined(separator: ", ")
            return (text: "\(names) (\(Self.displayName(side)))", level: Self.describe(notes.map(\.strength).max() ?? 0))
        }
        if sides[0].level == sides[1].level {
            return pair + " \(sides[0].text) and \(sides[1].text) are both \(sides[0].level)."
        }
        return pair + " \(sides[0].text) is \(sides[0].level); \(sides[1].text) is \(sides[1].level)."
    }
}

extension KeyDetector {
    /// Best key, runner-up and their probability margin. First index wins ties, as numpy argmax.
    static func rankedPair(_ probabilities: [Double]) -> (MusicalKey, MusicalKey, Double) {
        var best = 0, second = -1
        for index in probabilities.indices.dropFirst() {
            if probabilities[index] > probabilities[best] { second = best; best = index }
            else if second < 0 || probabilities[index] > probabilities[second] { second = index }
        }
        if second < 0 { second = best == 0 ? 1 : 0 }
        let keys = MusicalKey.allCases
        return (keys[best], keys[second], max(0, min(1, probabilities[best] - probabilities[second])))
    }
}
