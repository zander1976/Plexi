/* No NPU that we can reach */
#include "outside.h"
#include "outside_npu.h"

int32_t npu_open(const uint8_t *shape, int32_t shapes, const uint8_t *weights, int32_t many, int32_t who) { return 1; }
void npu_think(const float *in, int32_t many) { }
float npu_part(int32_t which) { return 0; }
int32_t npu_runs_on(int32_t who) { return 0; }
void npu_why(void) { }
