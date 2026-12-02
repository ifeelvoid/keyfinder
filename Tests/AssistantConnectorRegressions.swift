import Foundation

/// One-click assistant connection must add only KeyFinder's entry, keep everything else,
/// back up the original, update an outdated path, disconnect cleanly, and refuse to edit a
/// file it cannot parse.
///
/// swiftc Tests/AssistantConnectorRegressions.swift Sources/KeyFinder/Utilities/AssistantConnector.swift \
///   -o /tmp/assistant-connector && /tmp/assistant-connector
@main
enum AssistantConnectorRegressions {
    static func main() throws {
        let fm = FileManager.default
        let home = fm.temporaryDirectory.appendingPathComponent("kf-connector-\(UUID().uuidString)")
        defer { try? fm.removeItem(at: home) }
        let server = "/Applications/KeyFinder.app/Contents/MacOS/keyfinder-mcp"
        let installed: Set<String> = ["com.anthropic.claudefordesktop", "com.openai.codex", "com.microsoft.VSCode"]
        let connector = AssistantConnector(home: home, serverPath: server, isAppInstalled: installed.contains)
        typealias A = AssistantConnector.Assistant

        func write(_ text: String, _ url: URL) throws {
            try fm.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            try Data(text.utf8).write(to: url)
        }
        func write(_ text: String, _ assistant: A) throws { try write(text, assistant.configFiles(home: home)[0].url) }
        func read(_ url: URL) -> String { try! String(contentsOf: url, encoding: .utf8) }
        func read(_ assistant: A) -> String { read(assistant.configFiles(home: home)[0].url) }
        func json(_ url: URL) -> [String: Any] {
            try! JSONSerialization.jsonObject(with: Data(read(url).utf8)) as! [String: Any]
        }
        func json(_ assistant: A) -> [String: Any] { json(assistant.configFiles(home: home)[0].url) }
        let claudeApp = A.claude.configFiles(home: home)[0].url
        let claudeCodeURL = A.claude.configFiles(home: home)[1].url

        // Not installed: Grok Build (no ~/.grok).
        precondition(connector.status(.grokBuild) == .notInstalled)
        do { try connector.connect(.grokBuild); preconditionFailure("connected a missing app") } catch {}

        // Claude app only (no ~/.claude.json yet): one row, connect creates the app's file only.
        precondition(connector.status(.claude) == .notConnected)
        try connector.connect(.claude)
        precondition(connector.status(.claude) == .connected)
        precondition(!fm.fileExists(atPath: claudeCodeURL.path), "created Claude Code settings that did not exist")
        let claude = json(claudeApp)["mcpServers"] as! [String: Any]
        precondition((claude["keyfinder"] as! [String: Any])["command"] as? String == server)
        precondition(read(claudeApp).contains("/Applications/KeyFinder.app"), "slashes were escaped")

        // Claude Code appears: the same Claude row now needs both files, and connects both.
        try write(#"{"numStartups": 3, "mcpServers": {"vercel": {"type": "http", "url": "https://example.test"}}, "projects": {"/a": {"x": true}}}"#, claudeCodeURL)
        try fm.setAttributes([.posixPermissions: 0o600], ofItemAtPath: claudeCodeURL.path)
        precondition(connector.status(.claude) == .notConnected, "half-connected Claude reported as connected")
        try connector.connect(.claude)
        precondition(connector.status(.claude) == .connected)
        let code = json(claudeCodeURL)
        let codeServers = code["mcpServers"] as! [String: Any]
        precondition(codeServers["vercel"] != nil && code["numStartups"] as? Int == 3 && code["projects"] != nil)
        precondition((codeServers["keyfinder"] as! [String: Any])["type"] as? String == "stdio")
        precondition(fm.fileExists(atPath: claudeCodeURL.path + ".keyfinder-backup"), "no backup")
        precondition(((try? fm.attributesOfItem(atPath: claudeCodeURL.path))?[.posixPermissions] as? Int) == 0o600, "permissions changed")
        try connector.disconnect(.claude)
        let afterDisconnect = json(claudeCodeURL)["mcpServers"] as! [String: Any]
        precondition(afterDisconnect["keyfinder"] == nil && afterDisconnect["vercel"] != nil)
        precondition((json(claudeApp)["mcpServers"] as! [String: Any])["keyfinder"] == nil)
        precondition(connector.status(.claude) == .notConnected)

        // One unreadable Claude file: nothing is written to either file.
        try write("{\n  // note\n}\n", claudeCodeURL)
        let appBefore = read(claudeApp)
        precondition(connector.status(.claude) == .unreadable)
        do { try connector.connect(.claude); preconditionFailure("edited with an unreadable file") } catch {}
        precondition(read(claudeApp) == appBefore, "readable file changed although the other was unreadable")

        // ChatGPT / Codex TOML: an outdated table (with a sub-table) is replaced, others kept.
        try write("""
        model = "gpt-5"

        [mcp_servers.keyfinder]
        command = "/old/KeyFinder.app/Contents/MacOS/keyfinder-mcp"

        [mcp_servers.keyfinder.env]
        A = "1"

        [mcp_servers.vercel]
        url = "https://example.test"
        """, .chatGPT)
        precondition(connector.status(.chatGPT) == .outdated("/old/KeyFinder.app/Contents/MacOS/keyfinder-mcp"))
        try connector.connect(.chatGPT)
        let toml = read(.chatGPT)
        precondition(connector.status(.chatGPT) == .connected)
        precondition(toml.contains("model = \"gpt-5\"") && toml.contains("[mcp_servers.vercel]") && toml.contains("url = \"https://example.test\""))
        precondition(!toml.contains("/old/") && !toml.contains("keyfinder.env"))
        precondition(toml.components(separatedBy: "[mcp_servers.keyfinder]").count == 2, "duplicate table")
        try connector.connect(.chatGPT)
        precondition(read(.chatGPT) == toml, "connecting twice changed the file")
        try connector.disconnect(.chatGPT)
        precondition(!(read(.chatGPT)).contains("keyfinder") && (read(.chatGPT)).contains("[mcp_servers.vercel]"))

        // Grok Build uses the same TOML table in ~/.grok/config.toml; its other settings survive.
        try write("[ui]\nyolo = false\n", .grokBuild)
        precondition(connector.status(.grokBuild) == .notConnected)
        try connector.connect(.grokBuild)
        precondition(connector.status(.grokBuild) == .connected)
        precondition(read(.grokBuild) == "[ui]\nyolo = false\n\n[mcp_servers.keyfinder]\ncommand = \"\(server)\"\nargs = []\n")
        try connector.disconnect(.grokBuild)
        precondition(read(.grokBuild) == "[ui]\nyolo = false\n")

        // VS Code uses "servers"; a file with comments (JSONC) is refused, not rewritten.
        try write("{\n  // my servers\n  \"servers\": {}\n}\n", .vsCode)
        let original = read(.vsCode)
        precondition(connector.status(.vsCode) == .unreadable)
        do { try connector.connect(.vsCode); preconditionFailure("rewrote an unreadable file") } catch {}
        precondition(read(.vsCode) == original, "unreadable file was changed")
        try write("{\"servers\": {}}", .vsCode)
        try connector.connect(.vsCode)
        precondition(((json(.vsCode)["servers"] as! [String: Any])["keyfinder"]) != nil)

        print("PASS: connect, update, disconnect, backups, permissions and unreadable files across all assistants")
    }
}
