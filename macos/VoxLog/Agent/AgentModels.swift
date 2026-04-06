import Foundation

// MARK: - Agent

struct Agent: Codable, Identifiable, Hashable {
    let id: String
    var name: String
    var emoji: String
    var agentType: AgentType
    var parentId: String?

    // Binding to external system (OpenClaw / 小龙虾)
    var externalSystem: String?
    var externalAgentRef: String?
    var bindingStatus: BindingStatus

    var isArchived: Bool

    enum AgentType: String, Codable {
        case systemDefault = "system_default"
        case userCreated = "user_created"
    }

    enum BindingStatus: String, Codable {
        case unbound
        case bound
    }

    init(
        id: String,
        name: String,
        emoji: String,
        agentType: AgentType = .userCreated,
        parentId: String? = nil,
        externalSystem: String? = nil,
        externalAgentRef: String? = nil,
        bindingStatus: BindingStatus = .unbound,
        isArchived: Bool = false
    ) {
        self.id = id
        self.name = name
        self.emoji = emoji
        self.agentType = agentType
        self.parentId = parentId
        self.externalSystem = externalSystem
        self.externalAgentRef = externalAgentRef
        self.bindingStatus = bindingStatus
        self.isArchived = isArchived
    }
}

// MARK: - Group

struct AgentGroup: Codable, Identifiable, Hashable {
    let id: String
    var title: String
    var emoji: String
    var memberAgentIds: [String]
}

// MARK: - Owner Identity

struct OwnerIdentity {
    static let selfId = "gilbert"
    static let displayName = "Gilbert"
}

// MARK: - Default Agents

extension Agent {
    static let defaults: [Agent] = [
        Agent(id: "claude-code", name: "Claude Code", emoji: "👨‍💻", agentType: .systemDefault),
        Agent(id: "claude-code/office-hours", name: "Office Hours", emoji: "🧑‍💼", agentType: .systemDefault, parentId: "claude-code"),
        Agent(id: "claude-code/ceo-review", name: "CEO Review", emoji: "👔", agentType: .systemDefault, parentId: "claude-code"),
        Agent(id: "claude-code/eng-review", name: "Eng Review", emoji: "🔧", agentType: .systemDefault, parentId: "claude-code"),
        Agent(id: "claude-code/design-review", name: "Design Review", emoji: "🎨", agentType: .systemDefault, parentId: "claude-code"),
        Agent(id: "claude-mac", name: "Claude for Mac", emoji: "🖥️", agentType: .systemDefault),
        Agent(id: "claude-mac/chat", name: "Chat", emoji: "💬", agentType: .systemDefault, parentId: "claude-mac"),
        Agent(id: "claude-mac/cowork", name: "Co-work", emoji: "🤝", agentType: .systemDefault, parentId: "claude-mac"),
        Agent(id: "openclaw", name: "OpenClaw", emoji: "🦞", agentType: .systemDefault),
        Agent(id: "osborn", name: "Osborn", emoji: "🧠", agentType: .systemDefault),
        Agent(id: "general", name: "General", emoji: "📝", agentType: .systemDefault),
    ]
}
