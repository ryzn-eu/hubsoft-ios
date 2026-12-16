// HubSoft Engine, GPL-3.0-only
import Foundation

public enum HorizonRoute: Equatable {
    case dashboard, aura
    public static func parse(_ url: URL) -> Self? {
        switch url.absoluteString {
        case "hubsoftengine://dashboard": return .dashboard
        case "hubsoftengine://aura": return .aura
        default: return nil
        }
    }
}
