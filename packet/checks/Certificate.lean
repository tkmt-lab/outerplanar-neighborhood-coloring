import Check

namespace OpenUM

def fixedPacket : String := include_str "candidate.json"

theorem small_checked : small = true := by native_decide
theorem fixed_packet_checked : acceptsText fixedPacket = true := by native_decide

#print axioms small_checked
#print axioms fixed_packet_checked
end OpenUM
