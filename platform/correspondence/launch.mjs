// Private smoke test. The public site is unchanged.
import {bootProfile} from './profiles.mjs';
const status = document.querySelector('[role=status]');
const controls = document.querySelectorAll('button[data-profile]');
function failed() { status.textContent = 'Boot failed. Reload to try again.'; }
for (const control of controls) {
  control.addEventListener('click', async () => {
    for (const el of controls) el.disabled = true;
    status.textContent = 'Verifying and starting Linux…';
    try {
      const vm = await bootProfile(control.dataset.profile, './', failed);
      let output = '', sent = false;
      vm.add_listener('serial0-output-byte', byte => {
        output = (output + String.fromCharCode(byte)).slice(-200);
        if (!sent && /# $/.test(output)) {
          sent = true;
          vm.serial0_send("echo PRO''BE_OK\n");
        }
        if (/\nPROBE_OK\r?\n/.test(output)) {
          status.textContent = 'Shell responded. Test complete. Reload to run again.';
          vm.destroy();
        }
      });
    } catch { failed(); }
  });
}
