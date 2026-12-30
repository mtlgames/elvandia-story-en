# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 0. Setup in progress. No build yet.
- **Done:** repo wired (hook, check, smoke, instructions), dump identified (SLPM-66585, DVD, 2048-byte sectors), emulators, BIOS and disc tools fetched.
- **Next:** phase 1, research and recon. Starting points: ISO9660 root holds `SYSTEM.CNF` (LBA 323), `SLPM_665.85` (LBA 324, 3,735,016 bytes), `MODULES/` (LBA 262), `DATA/` (LBA 263), `DI.` (LBA 1813720, 128 bytes).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
