//! Hook entry point that forwards one event to the hook server.
//!
//! Any event the server does not take runs through `CLINE_HOOKS_FALLBACK` (default `fai-hooks`),
//! which is the Python entry point.

use std::io::{Read, Write};
use std::os::unix::net::UnixStream;
use std::os::unix::process::CommandExt;
use std::path::PathBuf;
use std::process::{exit, Command, Stdio};
use std::time::{Duration, Instant, SystemTime};

const VERSION: u64 = 2;
const ACK_SECONDS: u64 = 5;
const START_SECONDS: u64 = 1;
const UNAVAILABLE_SECONDS: u64 = 600;
const SERVER_ENV: [&str; 7] =
    ["PATH", "HOME", "XDG_RUNTIME_DIR", "PYTHONPATH", "VIRTUAL_ENV", "LLM_PROMPTS_HOME", "XDG_DATA_HOME"];
const MAX_REPLY_BYTES: usize = 64 * 1024 * 1024;

fn socket_path() -> Option<PathBuf> {
    let key = std::env::var("CLINE_HOOKS_INSTALL_KEY").ok().filter(|key| !key.is_empty())?;
    let runtime = std::env::var("XDG_RUNTIME_DIR").ok().filter(|dir| !dir.is_empty())?;
    Some(PathBuf::from(runtime).join("cline-hooks").join(key).join("hook.sock"))
}

fn fallback_program() -> String {
    std::env::var("CLINE_HOOKS_FALLBACK").unwrap_or_else(|_| "fai-hooks".to_owned())
}

fn unavailable_mark(socket: &std::path::Path) -> Option<PathBuf> {
    Some(socket.parent()?.join("server-unavailable"))
}

fn recently_unavailable(mark: &std::path::Path) -> bool {
    let age = std::fs::metadata(mark)
        .and_then(|meta| meta.modified())
        .ok()
        .and_then(|time| SystemTime::now().duration_since(time).ok());
    age.is_some_and(|age| age < Duration::from_secs(UNAVAILABLE_SECONDS))
}

/// Starts the server detached and waits for its socket. Marks the server unavailable if it cannot start.
fn start_server(socket: &std::path::Path) -> Option<UnixStream> {
    let mark = unavailable_mark(socket)?;
    if recently_unavailable(&mark) {
        return None;
    }
    let key = std::env::var("CLINE_HOOKS_INSTALL_KEY").ok()?;
    let keep = |name: &str| SERVER_ENV.contains(&name) || name.starts_with("CLINE_HOOKS_");
    let child = Command::new(fallback_program())
        .arg("serve")
        .env_clear()
        .envs(std::env::vars().filter(|(name, _)| keep(name)))
        .env("CLINE_HOOKS_INSTALL_KEY", key)
        .current_dir("/")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .process_group(0)
        .spawn();
    let touch = || {
        let _ = std::fs::write(&mark, b"");
    };
    let Ok(mut child) = child else {
        touch();
        return None;
    };
    let deadline = Instant::now() + Duration::from_secs(START_SECONDS);
    while Instant::now() < deadline {
        if let Ok(conn) = UnixStream::connect(socket) {
            return Some(conn);
        }
        if child.try_wait().ok().flatten().is_some_and(|status| !status.success()) {
            touch();
            return None;
        }
        std::thread::sleep(Duration::from_millis(20));
    }
    None
}

fn request(stdin: &str) -> Option<Vec<u8>> {
    let cwd = std::env::current_dir().ok()?;
    let env: serde_json::Map<String, serde_json::Value> = std::env::vars_os()
        .filter_map(|(key, value)| Some((key.into_string().ok()?, value.into_string().ok()?.into())))
        .collect();
    let body = serde_json::json!({
        "v": VERSION,
        "cwd": cwd.to_str()?,
        "env": env,
        "stdin": stdin,
        "ppid": std::os::unix::process::parent_id(),
    });
    serde_json::to_vec(&body).ok()
}

/// Returns the exit status, or None where the server did not start the event.
fn forward(stdin: &str) -> Option<i32> {
    if std::env::var("CLINE_HOOKS_SERVER").is_ok_and(|value| matches!(value.as_str(), "0" | "false" | "no" | "off")) {
        return None;
    }
    let socket = socket_path()?;
    let mut conn = match UnixStream::connect(&socket) {
        Ok(conn) => conn,
        Err(_) => start_server(&socket)?,
    };
    let body = request(stdin)?;
    conn.set_read_timeout(Some(Duration::from_secs(ACK_SECONDS))).ok()?;
    conn.write_all(&u32::try_from(body.len()).ok()?.to_be_bytes()).ok()?;
    conn.write_all(&body).ok()?;
    let mut first = [0u8; 1];
    conn.read_exact(&mut first).ok()?;
    if first != *b"A" {
        return None;
    }
    conn.write_all(b"G").ok()?;
    conn.set_read_timeout(None).ok()?;
    Some(read_reply(&mut conn))
}

fn read_reply(conn: &mut UnixStream) -> i32 {
    let reply = read_json(conn).unwrap_or(serde_json::Value::Null);
    let Some(reply) = reply.as_object() else {
        eprintln!("The hook server started the event but sent no answer, so the event is allowed");
        return 0;
    };
    let text = |name: &str| reply.get(name).and_then(|value| value.as_str()).unwrap_or("").to_owned();
    print!("{}", text("stdout"));
    eprint!("{}", text("stderr"));
    let _ = std::io::stdout().flush();
    i32::try_from(reply.get("code").and_then(|code| code.as_i64()).unwrap_or(0)).unwrap_or(0)
}

fn read_json(conn: &mut UnixStream) -> Option<serde_json::Value> {
    let mut header = [0u8; 4];
    conn.read_exact(&mut header).ok()?;
    let size = u32::from_be_bytes(header) as usize;
    if size > MAX_REPLY_BYTES {
        return None;
    }
    let mut body = vec![0u8; size];
    conn.read_exact(&mut body).ok()?;
    serde_json::from_slice(&body).ok()
}

fn fallback(stdin: &str) -> ! {
    let child = Command::new(fallback_program()).args(std::env::args_os().skip(1)).stdin(Stdio::piped()).spawn();
    let Ok(mut child) = child else {
        eprintln!("fai-hooks-stub: cannot run the fallback entry point, so the event is allowed");
        exit(0);
    };
    if let Some(mut pipe) = child.stdin.take() {
        let _ = pipe.write_all(stdin.as_bytes());
    }
    exit(child.wait().ok().and_then(|status| status.code()).unwrap_or(0));
}

fn main() {
    let mut stdin = String::new();
    // Claude Code sends one JSON line. A read error leaves what arrived, which the fallback gets as is.
    let _ = std::io::stdin().read_to_string(&mut stdin);
    if std::env::args_os().len() == 1 {
        if let Some(code) = forward(&stdin) {
            exit(code);
        }
    }
    fallback(&stdin);
}
