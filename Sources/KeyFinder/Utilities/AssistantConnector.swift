import Foundation

/// One-click connection of `keyfinder-mcp` to AI assistants by editing each assistant's own
/// MCP config file. Only KeyFinder's entry is added, updated or removed; every other setting
/// is kept, and the original file is copied to `<name>.keyfinder-backup` before the first edit.
struct AssistantConnector {
    enum Assistant: String, CaseIterable, Identifiable {
        case claude, chatGPT, grokBuild, vsCode

        var id: String { rawValue }

        var name: String {
            switch self {
            case .claude: return "Claude"
            case .chatGPT: return "ChatGPT and Codex"
            case .grokBuild: return "Grok Build"
            case .vsCode: return "VS Code"
            }
        }

        /// What the user has to do after connecting for the assistant to pick KeyFinder up.
        var finishStep: String {
            switch self {
            case .claude: return "Quit and reopen Claude (and start a new Claude Code session) to finish."
            case .chatGPT: return "Quit and reopen ChatGPT (or start a new Codex session) to finish."
            case .grokBuild: return "Start a new Grok Build session to finish."
            case .vsCode: return "Reload VS Code to finish."
            }
        }

        /// Every settings file the assistant reads. Claude's chat and its Code tab (or the
        /// `claude` command) keep separate files, so one row connects both.
        func configFiles(home: URL) -> [ConfigFile] {
            switch self {
            case .claude:
                return [ConfigFile(url: home.appendingPathComponent("Library/Application Support/Claude/claude_desktop_config.json"),
                                   format: .json(serversKey: "mcpServers", stdioType: false),
                                   detection: .app(["com.anthropic.claudefordesktop"])),
                        ConfigFile(url: home.appendingPathComponent(".claude.json"),
                                   format: .json(serversKey: "mcpServers", stdioType: true), detection: .file)]
            case .chatGPT:
                // The current ChatGPT app is built on Codex and reads Codex's settings.
                return [ConfigFile(url: home.appendingPathComponent(".codex/config.toml"), format: .toml,
                                   detection: .appOrFolder(["com.openai.chat", "com.openai.codex"]))]
            case .grokBuild:
                return [ConfigFile(url: home.appendingPathComponent(".grok/config.toml"), format: .toml,
                                   detection: .appOrFolder([]))]
            case .vsCode:
                return [ConfigFile(url: home.appendingPathComponent("Library/Application Support/Code/User/mcp.json"),
                                   format: .json(serversKey: "servers", stdioType: true),
                                   detection: .appOrFolder(["com.microsoft.VSCode"]))]
            }
        }
    }

    struct ConfigFile {
        enum Format { case json(serversKey: String, stdioType: Bool), toml }
        /// How to tell the assistant is installed: its app, the file itself, or the file's folder.
        enum Detection { case app([String]), file, appOrFolder([String]) }

        let url: URL
        let format: Format
        let detection: Detection
    }

    enum Status: Equatable {
        case notInstalled
        case notConnected
        case connected
        /// Connected to a different copy of the server, for example an older KeyFinder.
        case outdated(String)
        /// A config file exists but is not plain JSON/TOML KeyFinder can safely edit.
        case unreadable
    }

    enum ConnectError: LocalizedError {
        case unreadable(URL)
        case notInstalled(String)

        var errorDescription: String? {
            switch self {
            case let .unreadable(url):
                return "KeyFinder could not safely read \(url.path), so nothing was changed. Add KeyFinder by hand using docs/AI-ASSISTANT.md."
            case let .notInstalled(name):
                return "\(name) does not appear to be installed."
            }
        }
    }

    static let serverName = "keyfinder"

    let home: URL
    let serverPath: String
    /// Whether an app with this bundle identifier is installed; injected so tests need no apps.
    let isAppInstalled: (String) -> Bool

    private var fileManager: FileManager { .default }

    /// The assistant's settings files that belong to something installed on this Mac.
    func installedFiles(_ assistant: Assistant) -> [ConfigFile] {
        assistant.configFiles(home: home).filter { file in
            switch file.detection {
            case let .app(ids): return ids.contains(where: isAppInstalled)
            case .file: return fileManager.fileExists(atPath: file.url.path)
            case let .appOrFolder(ids):
                return ids.contains(where: isAppInstalled)
                    || fileManager.fileExists(atPath: file.url.deletingLastPathComponent().path)
            }
        }
    }

    func status(_ assistant: Assistant) -> Status {
        let files = installedFiles(assistant)
        guard !files.isEmpty else { return .notInstalled }
        var statuses: [Status] = []
        for file in files {
            guard fileManager.fileExists(atPath: file.url.path) else { statuses.append(.notConnected); continue }
            guard let command = try? currentCommand(file) else { return .unreadable }
            guard let command else { statuses.append(.notConnected); continue }
            statuses.append(command == serverPath ? .connected : .outdated(command))
        }
        if let outdated = statuses.first(where: { if case .outdated = $0 { return true }; return false }) { return outdated }
        return statuses.allSatisfy { $0 == .connected } ? .connected : .notConnected
    }

    func connect(_ assistant: Assistant) throws {
        let files = installedFiles(assistant)
        guard !files.isEmpty else { throw ConnectError.notInstalled(assistant.name) }
        try edit(files) { file, data in try setting(data, file: file, add: true) }
    }

    func disconnect(_ assistant: Assistant) throws {
        let files = assistant.configFiles(home: home).filter { fileManager.fileExists(atPath: $0.url.path) }
        try edit(files) { file, data in try setting(data, file: file, add: false) }
    }

    // MARK: - File handling

    private func setting(_ data: Data?, file: ConfigFile, add: Bool) throws -> Data {
        switch file.format {
        case .toml: return Self.tomlSetting(data, command: add ? serverPath : nil)
        case let .json(key, stdioType): return try jsonSetting(data, serversKey: key, stdioType: stdioType, add: add)
        }
    }

    /// Works out every file's new contents first, so one unreadable file leaves all of them untouched.
    private func edit(_ files: [ConfigFile], _ transform: (ConfigFile, Data?) throws -> Data) throws {
        var pending: [(url: URL, existing: Data?, updated: Data)] = []
        for file in files {
            let existing = fileManager.fileExists(atPath: file.url.path) ? try Data(contentsOf: file.url) : nil
            let updated: Data
            do { updated = try transform(file, existing) } catch { throw ConnectError.unreadable(file.url) }
            if updated != existing { pending.append((file.url, existing, updated)) }
        }
        for (url, existing, updated) in pending {
            try fileManager.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            let permissions = (try? fileManager.attributesOfItem(atPath: url.path))?[.posixPermissions]
            if existing != nil {
                let backup = url.appendingPathExtension("keyfinder-backup")
                if !fileManager.fileExists(atPath: backup.path) { try fileManager.copyItem(at: url, to: backup) }
            }
            try updated.write(to: url, options: .atomic)
            if let permissions { try fileManager.setAttributes([.posixPermissions: permissions], ofItemAtPath: url.path) }
        }
    }

    private func currentCommand(_ file: ConfigFile) throws -> String?? {
        let data = try Data(contentsOf: file.url)
        switch file.format {
        case .toml:
            guard let text = String(data: data, encoding: .utf8) else { throw ConnectError.unreadable(file.url) }
            return .some(Self.tomlCommand(in: text))
        case let .json(key, _):
            let servers = try Self.jsonObject(data)[key] as? [String: Any]
            let entry = servers?[Self.serverName] as? [String: Any]
            return .some(entry?["command"] as? String)
        }
    }

    // MARK: - JSON assistants

    private static func jsonObject(_ data: Data) throws -> [String: Any] {
        if data.allSatisfy({ $0 == 0x20 || $0 == 0x0A || $0 == 0x0D || $0 == 0x09 }) { return [:] }
        guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw CocoaError(.fileReadCorruptFile)
        }
        return object
    }

    private func jsonSetting(_ data: Data?, serversKey key: String, stdioType: Bool, add: Bool) throws -> Data {
        var root = try data.map(Self.jsonObject) ?? [:]
        var servers = root[key] as? [String: Any] ?? [:]
        if add {
            var entry: [String: Any] = ["command": serverPath, "args": [String]()]
            if stdioType { entry["type"] = "stdio" }
            servers[Self.serverName] = entry
        } else {
            guard servers[Self.serverName] != nil else { return data ?? Data() }
            servers[Self.serverName] = nil
        }
        root[key] = servers
        return try JSONSerialization.data(withJSONObject: root, options: [.prettyPrinted, .withoutEscapingSlashes])
    }

    // MARK: - ChatGPT / Codex and Grok Build (TOML)

    private static let tomlHeader = "[mcp_servers.\(serverName)]"

    /// Lines of the `[mcp_servers.keyfinder]` table and its sub-tables, as a range per block.
    private static func tomlBlocks(_ lines: [String]) -> [Range<Int>] {
        var blocks: [Range<Int>] = []
        var start: Int?
        for (index, raw) in lines.enumerated() {
            let line = raw.trimmingCharacters(in: .whitespaces)
            guard line.hasPrefix("[") else { continue }
            let ours = line == tomlHeader || line.hasPrefix("[mcp_servers.\(serverName).")
            if let open = start, !ours { blocks.append(open..<index); start = nil }
            if ours, start == nil { start = index }
        }
        if let open = start { blocks.append(open..<lines.count) }
        return blocks
    }

    static func tomlCommand(in text: String) -> String? {
        let lines = text.components(separatedBy: "\n")
        for block in tomlBlocks(lines) {
            for line in lines[block] {
                let parts = line.split(separator: "=", maxSplits: 1).map { $0.trimmingCharacters(in: .whitespaces) }
                guard parts.count == 2, parts[0] == "command" else { continue }
                return unquote(parts[1])
            }
        }
        return nil
    }

    /// Replaces KeyFinder's table with one pointing at `command`, or removes it when nil.
    static func tomlSetting(_ data: Data?, command: String?) -> Data {
        var lines = (data.flatMap { String(data: $0, encoding: .utf8) } ?? "").components(separatedBy: "\n")
        for block in tomlBlocks(lines).reversed() { lines.removeSubrange(block) }
        while lines.last?.trimmingCharacters(in: .whitespaces).isEmpty == true { lines.removeLast() }
        if let command {
            if !lines.isEmpty { lines.append("") }
            lines += [tomlHeader, "command = \(quote(command))", "args = []"]
        }
        return Data((lines.joined(separator: "\n") + (lines.isEmpty ? "" : "\n")).utf8)
    }

    private static func quote(_ value: String) -> String {
        "\"" + value.replacingOccurrences(of: "\\", with: "\\\\").replacingOccurrences(of: "\"", with: "\\\"") + "\""
    }

    private static func unquote(_ value: String) -> String {
        let text = value.trimmingCharacters(in: .whitespaces)
        // TOML literal strings ('...') have no escapes; basic strings ("...") escape \ and ".
        if text.hasPrefix("'"), let end = text.dropFirst().firstIndex(of: "'") {
            return String(text[text.index(after: text.startIndex)..<end])
        }
        guard text.hasPrefix("\"") else { return text }
        var result = ""
        var escaped = false
        for character in text.dropFirst() {
            if escaped { result.append(character); escaped = false }
            else if character == "\\" { escaped = true }
            else if character == "\"" { break }
            else { result.append(character) }
        }
        return result
    }
}
