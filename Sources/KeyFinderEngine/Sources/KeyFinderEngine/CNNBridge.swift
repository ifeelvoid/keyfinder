import Foundation

/// Bridges to the MusicalKeyCNN Python backend via subprocess.
public class CNNBridge {
    private let venvPython: String
    private let bridgeScript: String

    public init(venvPath: String? = nil, bridgeScriptPath: String? = nil) {
        let cnnDir = Bundle.main.bundleURL.appendingPathComponent("Contents/Resources/cnn-backend").path
        self.venvPython = venvPath ?? "\(cnnDir)/venv/bin/python3"
        self.bridgeScript = bridgeScriptPath ?? "\(cnnDir)/cnn_bridge.py"
    }

    /// Detect key using the CNN model.
    /// Returns (camelot, keyName, confidence) or nil on failure.
    public func detectKey(for filePath: String) async throws -> (camelot: String, key: String, confidence: Double) {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: venvPython)
        process.arguments = [bridgeScript, filePath]

        let stdoutPipe = Pipe()
        let stderrPipe = Pipe()
        process.standardOutput = stdoutPipe
        process.standardError = stderrPipe

        try process.run()
        process.waitUntilExit()

        if process.terminationStatus != 0 {
            let stderr = String(data: stderrPipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
            throw NSError(domain: "CNNBridge", code: Int(process.terminationStatus),
                          userInfo: [NSLocalizedDescriptionKey: stderr.trimmingCharacters(in: .whitespacesAndNewlines)])
        }

        let stdout = String(data: stdoutPipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
        guard let data = stdout.data(using: .utf8),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let camelot = json["camelot"] as? String,
              let key = json["key"] as? String,
              let confidence = json["confidence"] as? Double else {
            throw NSError(domain: "CNNBridge", code: -1,
                          userInfo: [NSLocalizedDescriptionKey: "Invalid JSON response from CNN bridge"])
        }

        return (camelot: camelot, key: key, confidence: confidence)
    }
}
