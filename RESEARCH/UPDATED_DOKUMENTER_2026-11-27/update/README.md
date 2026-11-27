# Lua package update for client 2026.10.28.09.54

This update rebases the Missions hooks and Sanctuary Onslaught values, and carries the nine Icebind Solo squad-scaling edits onto the current `KuvaPath` module. It is an overlay for the existing OpenWF Lua package installation.

1. Close Warframe.
2. Verify the overlay files against `SHA256SUMS`. Back up the installed copies of these files and the path in `remove.txt`.
3. Copy the `OpenWF` overlay into the game folder. Retire the single obsolete replacement listed in `remove.txt`.
4. Launch with OpenWF. Confirm package acceptance in the Lua logs and exercise the affected gameplay paths.

The installed overlay passed its offline compatibility audit on client `2026.10.28.09.54`. Gameplay acceptance is pending. See the [audit findings](../findings.md) for the verification scope and the rebuild procedure.
