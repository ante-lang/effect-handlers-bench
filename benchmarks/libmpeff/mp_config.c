// Linked into every libmpeff benchmark by Makefile.local; only configures libmprompt before main.
// macOS rejects madvise(MADV_FREE_REUSABLE) on gpool stacks (EPERM, "failed to reset memory"),
// so freed gstacks are decommitted instead.
#include "mprompt.h"

__attribute__((constructor)) static void mp_bench_config(void) {
  mp_config_t config = mp_config_default();
  config.stack_reset_decommits = true;
  mp_init(&config);
}
