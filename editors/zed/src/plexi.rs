//! Tells Zed how to start `plexi server`. All the rest is in python/server.py, and works for every editor.

use zed_extension_api::{self as zed, settings::LspSettings, LanguageServerId, Result, Worktree};

/// `plexi editor zed` writes its own place here, so it is found wherever your game is.
const MADE_BY: &str = "";

struct Plexi;

impl zed::Extension for Plexi {
    fn new() -> Self {
        Plexi
    }

    /// Where is plexi? What the settings say goes first, then the folder that is open (if that is plexi itself), then the PATH, then who made this.
    fn language_server_command(&mut self, _: &LanguageServerId, worktree: &Worktree) -> Result<zed::Command> {
        let said = LspSettings::for_worktree("plexi", worktree).ok().and_then(|all| all.binary);
        let (path, args) = said.map(|one| (one.path, one.arguments)).unwrap_or((None, None));
        let here = worktree
            .read_text_file("python/server.py")
            .ok()
            .map(|_| format!("{}/plexi", worktree.root_path()));
        let made_by = Some(MADE_BY.to_string()).filter(|one| !one.is_empty());
        let command = path.or(here).or_else(|| worktree.which("plexi")).or(made_by).ok_or(
            "There is no plexi on the PATH. Say where it is in the settings of Zed: \"lsp\": { \"plexi\": { \"binary\": { \"path\": \"/where/it/is/plexi\" } } }",
        )?;
        Ok(zed::Command {
            command,
            args: args.unwrap_or_else(|| vec!["server".into()]),
            env: worktree.shell_env(),
        })
    }
}

zed::register_extension!(Plexi);
