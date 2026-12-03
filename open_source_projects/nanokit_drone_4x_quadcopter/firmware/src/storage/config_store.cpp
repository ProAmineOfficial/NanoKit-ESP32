// SPDX-License-Identifier: AGPL-3.0-only
#include "storage/config_store.h" // Import the optional persistent configuration interface.

#include "config/feature_flags.h" // The AT24C256 feature flag prevents access before wiring is confirmed.

namespace nanokit { // © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

bool ConfigStore::begin() { // Initialize persistent storage conservatively and report whether it is usable.
#if NANOKIT_FEATURE_AT24C256 // Compile storage integration only after the hardware feature is explicitly enabled.
  available_ = false; // TODO: add verified address, page size, CRC, and atomic configuration slots.
  status_ = "AT24C256 enabled but driver integration is incomplete";
#else // Select the alternative compile-time feature branch.
  available_ = false; // A disabled device is unavailable by design, not treated as a runtime fault.
  status_ = "AT24C256 disabled pending verified wiring";
#endif // Close the compile-time feature selection.
  return available_; // Callers use this result to avoid reading or writing unavailable storage.
}

}  // namespace nanokit
