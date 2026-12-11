#include <stdint.h>

// These harnesses have no guest address-space mapping, so the production big-stack gate stays on the native test stack.
__attribute__((weak)) int dm_guest_as_contains(uintptr_t address) { (void)address; return 0; }
