import Foundation
import XCTest
import SourceKit

final class HorizonRouteTests: XCTestCase {
    func testRoutes() {
        XCTAssertEqual(HorizonRoute.parse(URL(string:"hubsoftengine://aura")!), .aura)
        XCTAssertEqual(HorizonRoute.parse(URL(string:"hubsoftengine://dashboard")!), .dashboard)
        for link in ["hubsoftengine://aura?url=https://example.com","hubsoftengine://pairing","hubsoftengine://certificate","hubsoftengine://dashboard#refresh","https://aura"] {
            XCTAssertNil(HorizonRoute.parse(URL(string: link)!))
        }
    }
}
