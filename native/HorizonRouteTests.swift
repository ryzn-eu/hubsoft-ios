import Foundation
import XCTest
import SourceKit

final class HorizonRouteTests: XCTestCase {
    func testRoutes() {
        XCTAssertEqual(HorizonRoute.parse(URL(string:"hubsoftengine://aura")!), .aura)
        XCTAssertEqual(HorizonRoute.parse(URL(string:"hubsoftengine://dashboard")!), .dashboard)
        XCTAssertEqual(HorizonRoute.parse(URL(string:"hubsoftengine://updates")!), .updates)
        for link in ["hubsoftengine://aura?url=https://example.com","hubsoftengine://pairing","hubsoftengine://certificate","hubsoftengine://dashboard#refresh","https://aura"] {
            XCTAssertNil(HorizonRoute.parse(URL(string: link)!))
        }
    }
}

extension HorizonRouteTests {
    func testSetupUsesObservedState() {
        for mask in 0..<32 {
            let active = mask & 1 != 0, paired = mask & 2 != 0, reachable = mask & 4 != 0
            let signed = mask & 8 != 0, answered = mask & 16 != 0
            let step = HorizonStage.next(pairing: active, paired: paired, reachable: reachable, signedIn: signed, answered: answered)
            XCTAssertEqual(step == .pair, active || !paired)
            XCTAssertEqual(step == .connection, !active && paired && !reachable)
            XCTAssertEqual(step == .account, !active && paired && reachable && !signed)
            XCTAssertEqual(step == .updates, !active && paired && reachable && signed && !answered)
            XCTAssertEqual(step == .ready, !active && paired && reachable && signed && answered)
        }
    }
}
