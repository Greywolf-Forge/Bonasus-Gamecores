// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>

typedef struct {
    const char *name;
    void (*address)(void);
} x5_entry_v1;
typedef struct {
    uint32_t version, size;
    const char *profile;
    uint32_t count, stride;
    const x5_entry_v1 *entries;
} x5_adapter_v1;
typedef const x5_adapter_v1 *(*x5_query_v1)(void);
