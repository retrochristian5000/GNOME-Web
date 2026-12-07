/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "config.h"

#import <Foundation/Foundation.h>

#ifndef __cplusplus
#error Expected the Objective-C++ frontend
#endif
#ifndef __has_feature
#define __has_feature(x) 0
#endif
#if !EPHY_OBJCPP_ARC || !__has_feature(objc_arc)
#error Objective-C++ ARC was configured but not activated for this .mm file
#endif

struct Owner {
  NSObject *object;
};

int
main ()
{
  @autoreleasepool {
    Owner owner { [[NSObject alloc] init] };
    return owner.object == nil;
  }
}
