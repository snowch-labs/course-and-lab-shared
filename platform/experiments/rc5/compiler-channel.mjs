// SPDX-License-Identifier: MIT
// Existing experiments explicitly opted into the UART before API v1.
import {compilerChannel as create} from '../../c-dev/rc5/compiler-channel.mjs';
export function compilerChannel(vm, signal, options) {
  return create({
    compilerEvents: vm.compilerEvents ?? true,
    add_listener: vm.add_listener?.bind(vm),
    remove_listener: vm.remove_listener?.bind(vm),
    serial_send_bytes: vm.serial_send_bytes?.bind(vm),
  }, signal, options);
}
