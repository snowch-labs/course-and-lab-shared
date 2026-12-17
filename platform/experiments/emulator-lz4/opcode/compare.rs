// SPDX-License-Identifier: MIT
#[test]
fn compare_guest_decodes() {
    use x64::state::{ExecutionMode::*, GuestIp};
    let mut seed = 0x9b34da81u32;
    for features in [0, cpu::features::ALL] {
        cpu::features::TEST_FEATURES.with(|f| f.set(features));
        for mode in [Real, Vm86, Protected16, Protected32, Compatibility16, Compatibility32, Long64] {
            for n in 0..4096 {
                let mut bytes = [0u8; 15];
                for byte in &mut bytes {
                    seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                    *byte = (seed >> 24) as u8;
                }
                let prefix: &[u8] = match n/256 {
                    0 => &[], 1 => &[0x0f], 2 => &[0x0f,0x38], 3 => &[0x0f,0x3a],
                    4 => &[0x66,0x0f], 5 => &[0xf2,0x0f], 6 => &[0xf3,0x0f],
                    7 => &[0x48], 8 => &[0xc4,0xe1,0x7d], 9 => &[0xc5,0xf8],
                    10 => &[0x66,0x0f,0x38], 11 => &[0x66,0x0f,0x3a],
                    12 => &[0xf0], 13 => &[0x67], _ => &[],
                };
                bytes[..prefix.len()].copy_from_slice(prefix);
                bytes[prefix.len()] = n as u8;
                let input = if n<3584 { &bytes[..] } else { &bytes[..n%15] };
                let at = GuestIp(0xfffc);
                let a = x64::baseline::decode(input, at, mode);
                let b = x64::decode::decode(input, at, mode);
                assert_eq!(format!("{a:?}"),format!("{b:?}"),"{mode:?} case {n}");
            }
        }
    }
}
