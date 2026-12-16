import unittest
import probe


class Selection(unittest.TestCase):
    def test_refuses_checkout(self):
        with self.assertRaisesRegex(ValueError, "outside Git"):
            probe.study(None, None, probe.HERE)

    def test_omitted_or_unexpected_rule(self):
        with self.assertRaisesRegex(ValueError, "count"):
            probe.x86_rules("")
        with self.assertRaisesRegex(ValueError, "registration"):
            probe.x86_rules('\tprintf "LLVM_TARGET(Other)"\n')

    def test_missing_native_or_leaking_registration(self):
        sizes = {"driver": 2, "cc1_main": 5, "cc1as_main": 3,
                 "cc1gen_reproducer_main": 0, "lldELF": 5}
        control = {name: sorted(f"LLVMInitialize{arch}{i}" for arch in ("X86", "AMDGPU")
                                for i in range(count)) for name, count in sizes.items()}
        trial = {name: [n for n in row if "X86" in n] for name, row in control.items()}
        probe.compare(control, trial)
        for broken in ({}, dict(trial, driver=[]), control,
                       dict(trial, lldELF=trial["driver"])):
            with self.assertRaises(ValueError):
                probe.compare(control, broken)
