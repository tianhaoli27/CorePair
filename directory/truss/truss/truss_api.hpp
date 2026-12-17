#pragma once
#include <bits/stdc++.h>
#include <sys/resource.h>
#include <openssl/sha.h>

// The two standalone entry points stay in their own namespace.
// Include the original translation unit unchanged for all callers.
#ifndef COMPACT
#define COMPACT
#endif
namespace truss_query {
#include "query.cpp"
}

