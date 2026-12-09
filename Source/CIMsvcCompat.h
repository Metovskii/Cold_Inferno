// Force-included by Doomlike*.Target.cs.
// UE 5.3 + MSVC 14.40+: ConcurrentLinearAllocator.h uses __has_feature, which MSVC does not define.
#pragma once
#if defined(_MSC_VER) && !defined(__clang__) && !defined(__has_feature)
#define __has_feature(x) 0
#endif
