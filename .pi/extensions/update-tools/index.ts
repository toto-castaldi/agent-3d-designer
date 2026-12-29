/**
 * Update tools — keeps SolidCraft and Blender up to date.
 *
 * When pi starts (not on /reload, /new, /resume or a fork) it runs
 * `agent-3d update-tools --startup text`, which returns at once: it prints what
 * the maker has not seen yet and leaves the work to a detached process. The
 * Claude Code SessionStart hook in .claude/settings.json runs the same command.
 *
 * Silent on failure: it never blocks or disturbs the session.
 */

import { execFile } from "node:child_process";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const START_TIMEOUT_MS = 15_000;

export default function (pi: ExtensionAPI) {
	pi.on("session_start", (event, ctx) => {
		if (event.reason !== "startup") return;
		execFile(
			"uv",
			["run", "--quiet", "agent-3d", "update-tools", "--startup", "text"],
			{ cwd: ctx.cwd, timeout: START_TIMEOUT_MS },
			(error, stdout) => {
				const message = stdout.trim();
				if (!error && message && ctx.hasUI) ctx.ui.notify(message, "info");
			},
		);
	});
}
