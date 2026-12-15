// Machine shapes for the v64 target (options of the patched v64 emulator,
// see platform/docs/spike-v64.md).

const A100 = {             // NVIDIA GA100 [A100 SXM4 40GB], 3D controller (class 0302), config space only
  vendor_id: 0x10de, device_id: 0x20b0, class_code: 0x030200, revision: 0xa1,
  subsystem_vendor_id: 0x10de, subsystem_id: 0x134f,
};

/**
 * The spike's GPU server (configs/gpu-server-8c.json): 2 sockets x 4 cores,
 * 2 NUMA nodes (SLIT 10/21) with half the RAM each, Q35 with two root ports:
 * port 0 -> PCIe switch -> 2 GPUs, port 1 -> 1 GPU.
 * Devices report numa_node -1 on this emulator build: it has one host bridge.
 */
export function gpuServer(memoryMB = 512) {
  const half = memoryMB * 1024 * 1024 / 2;
  if (!Number.isInteger(half / (1024 * 1024))) throw new Error('memoryMB must be even');
  return {
    machine_type: 'q35',
    cpu_cores: 8,
    cpu_sockets: 2,
    numa: {
      nodes: [{ cpus: [0, 1, 2, 3], memory_size: half }, { cpus: [4, 5, 6, 7], memory_size: half }],
      distances: [[10, 21], [21, 10]],
    },
    pcie_root_ports: 2,
    pcie_tree: [
      { root_port: 0, switch: { downstream: [A100, A100] } },
      { root_port: 1, endpoint: A100 },
    ],
  };
}
