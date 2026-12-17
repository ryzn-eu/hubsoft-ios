// HubSoft Engine, GPL-3.0-only
import Foundation

public enum HorizonRoute: Equatable {
    case dashboard, aura, updates
    public static func parse(_ url: URL) -> Self? {
        switch url.absoluteString {
        case "hubsoftengine://dashboard": return .dashboard
        case "hubsoftengine://aura": return .aura
        case "hubsoftengine://updates": return .updates
        default: return nil
        }
    }
}

public enum HorizonStage: Int, Equatable {
    case pair = 1, connection, account, updates, ready

    public static func next(pairing: Bool, paired: Bool, reachable: Bool, signedIn: Bool, answered: Bool) -> Self {
        guard !pairing, paired else { return .pair }
        guard reachable else { return .connection }
        guard signedIn else { return .account }
        return answered ? .ready : .updates
    }
}
