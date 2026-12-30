// SPDX-License-Identifier: MIT
// Madeira Nightly 225, WoW64. Select a different initial generation for
// NFS World only. Subsequent generations and the allocator stay unchanged.
#pragma once
#include <cstddef>
#include <string_view>

namespace Nfsw7 {
constexpr bool Target(std::string_view name) {
  constexpr std::string_view target = "nfsw.exe";
  if (name.size() != target.size()) return false;
  for (std::size_t i = 0; i < name.size(); ++i) {
    char c = name[i];
    if ('A' <= c && c <= 'Z') c = char(c - 'A' + 'a');
    if (c != target[i]) return false;
  }
  return true;
}

constexpr std::size_t FirstBytes(std::string_view app, const char* setting, std::size_t standard) {
  // Unset/empty and explicit 1 enable. Unknown settings stay on stock.
  if (!Target(app) || (setting && *setting && std::string_view{setting} != "1")) return standard;
  return 64U * 1024 * 1024;
}
} // namespace Nfsw7
