"""
Session checkpoint utilities for saving and restoring Claude Agent SDK conversations.

This module provides functionality to:
1. Copy session files (main + subagents) as checkpoints
2. Save checkpoints to database for long-term storage and cross-machine access
3. Restore checkpoints from database for replay with different prompts

Session files are stored in ~/.claude/projects/<encoded-cwd>/ as JSONL files.
The main session file is named by its session_id (e.g., 2c871e01-...).jsonl
Subagent files are named agent-<agentId>.jsonl and share the same sessionId.
"""

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# Optional asyncpg import - only needed if saving to DB
try:
    import asyncpg
except ImportError:
    asyncpg = None


@dataclass
class SessionCheckpoint:
    """Represents a checkpoint of a Claude Agent SDK session."""

    session_id: str
    iteration: int
    timestamp: str
    question_id: int
    forecast: dict

    # File paths (for local storage)
    main_conversation_path: Optional[Path] = None
    subagent_paths: list[Path] = field(default_factory=list)

    # JSONL content (for DB storage)
    main_conversation_jsonl: str = ""
    subagent_jsonls: dict[str, str] = field(default_factory=dict)  # agentId -> JSONL content

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "session_id": self.session_id,
            "iteration": self.iteration,
            "timestamp": self.timestamp,
            "question_id": self.question_id,
            "forecast": self.forecast,
            "main_conversation_path": str(self.main_conversation_path) if self.main_conversation_path else None,
            "subagent_paths": [str(p) for p in self.subagent_paths],
        }


def find_session_directory(session_id: str) -> Optional[Path]:
    """
    Find the Claude projects directory containing this session.

    Claude stores sessions in ~/.claude/projects/<encoded-cwd>/
    where the session file is named <session_id>.jsonl

    Args:
        session_id: The session ID to find

    Returns:
        Path to the project directory, or None if not found
    """
    claude_projects = Path.home() / ".claude" / "projects"

    if not claude_projects.exists():
        return None

    for project_dir in claude_projects.iterdir():
        if not project_dir.is_dir():
            continue
        session_file = project_dir / f"{session_id}.jsonl"
        if session_file.exists():
            return project_dir

    return None


def checkpoint_full_session(
    session_id: str,
    iteration: int,
    question_id: int,
    forecast: dict,
    output_dir: Path,
) -> SessionCheckpoint:
    """
    Copy ALL session files (main + subagents) as a checkpoint.

    This copies the complete conversation state including:
    - Main session file (the orchestrator conversation)
    - All agent-*.jsonl files (subagent conversations)

    Args:
        session_id: The session ID to checkpoint
        iteration: The iteration number (e.g., monitor iteration count)
        question_id: The Metaculus question ID
        forecast: The forecast data at this checkpoint
        output_dir: Base directory to save checkpoints to

    Returns:
        SessionCheckpoint object with file paths and content

    Raises:
        ValueError: If session not found
    """
    project_dir = find_session_directory(session_id)
    if not project_dir:
        raise ValueError(f"Session {session_id} not found in ~/.claude/projects/")

    # Create checkpoint directory
    checkpoint_dir = output_dir / "checkpoints" / f"iter_{iteration}"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    # Copy main session file
    main_file = project_dir / f"{session_id}.jsonl"
    main_dest = checkpoint_dir / f"{session_id}.jsonl"
    shutil.copy(main_file, main_dest)
    main_content = main_file.read_text()

    # Copy ALL subagent files (agent-*.jsonl)
    subagent_paths = []
    subagent_contents = {}
    for agent_file in project_dir.glob("agent-*.jsonl"):
        dest = checkpoint_dir / agent_file.name
        shutil.copy(agent_file, dest)
        subagent_paths.append(dest)

        # Extract agentId from filename (agent-4441ab45.jsonl -> 4441ab45)
        agent_id = agent_file.stem.replace("agent-", "")
        subagent_contents[agent_id] = agent_file.read_text()

    return SessionCheckpoint(
        session_id=session_id,
        iteration=iteration,
        timestamp=datetime.utcnow().isoformat(),
        question_id=question_id,
        forecast=forecast,
        main_conversation_path=main_dest,
        subagent_paths=subagent_paths,
        main_conversation_jsonl=main_content,
        subagent_jsonls=subagent_contents,
    )


def save_checkpoint_metadata(
    checkpoint: SessionCheckpoint,
    output_dir: Path,
) -> Path:
    """
    Save checkpoint metadata to a JSON file.

    This saves a lightweight index of all checkpoints without the full JSONL content.
    Useful for browsing checkpoints without loading full conversation data.

    Args:
        checkpoint: The checkpoint to save metadata for
        output_dir: Base directory for checkpoints

    Returns:
        Path to the metadata file
    """
    metadata_file = output_dir / "checkpoints" / "metadata.json"

    # Load existing metadata or create new
    existing = []
    if metadata_file.exists():
        try:
            existing = json.loads(metadata_file.read_text())
        except json.JSONDecodeError:
            existing = []

    # Add new checkpoint (avoid duplicates by session_id + iteration)
    existing = [
        c for c in existing
        if not (c["session_id"] == checkpoint.session_id and c["iteration"] == checkpoint.iteration)
    ]
    existing.append(checkpoint.to_dict())

    # Sort by iteration
    existing.sort(key=lambda x: x["iteration"])

    metadata_file.parent.mkdir(parents=True, exist_ok=True)
    metadata_file.write_text(json.dumps(existing, indent=2))

    return metadata_file


async def save_checkpoint_to_db(
    checkpoint: SessionCheckpoint,
    pool: "asyncpg.Pool",
) -> int:
    """
    Save checkpoint to PostgreSQL database for long-term storage.

    This stores the full JSONL content in the database, enabling:
    - Cross-machine replay (restore on any machine)
    - Long-term retention (no 30-day expiry)
    - SQL queries across checkpoints

    Args:
        checkpoint: The checkpoint to save
        pool: asyncpg connection pool

    Returns:
        The inserted row ID
    """
    if asyncpg is None:
        raise ImportError("asyncpg is required for database storage. Install with: pip install asyncpg")

    # Import here to avoid circular dependency
    from src.db.neon import get_table_name
    table = get_table_name("session_checkpoints")

    row = await pool.fetchrow(f"""
        INSERT INTO {table} (
            session_id,
            iteration,
            timestamp,
            question_id,
            forecast,
            main_conversation_jsonl,
            subagent_jsonls
        ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        ON CONFLICT (session_id, iteration)
        DO UPDATE SET
            timestamp = EXCLUDED.timestamp,
            forecast = EXCLUDED.forecast,
            main_conversation_jsonl = EXCLUDED.main_conversation_jsonl,
            subagent_jsonls = EXCLUDED.subagent_jsonls
        RETURNING id
    """,
        checkpoint.session_id,
        checkpoint.iteration,
        datetime.fromisoformat(checkpoint.timestamp),
        checkpoint.question_id,
        json.dumps(checkpoint.forecast),
        checkpoint.main_conversation_jsonl,
        json.dumps(checkpoint.subagent_jsonls),
    )

    return row["id"]


async def load_checkpoint_from_db(
    session_id: str,
    iteration: int,
    pool: "asyncpg.Pool",
) -> Optional[SessionCheckpoint]:
    """
    Load a checkpoint from the database.

    Args:
        session_id: The session ID
        iteration: The iteration number
        pool: asyncpg connection pool

    Returns:
        SessionCheckpoint or None if not found
    """
    if asyncpg is None:
        raise ImportError("asyncpg is required for database storage")

    # Import here to avoid circular dependency
    from src.db.neon import get_table_name
    table = get_table_name("session_checkpoints")

    row = await pool.fetchrow(f"""
        SELECT session_id, iteration, timestamp, question_id, forecast,
               main_conversation_jsonl, subagent_jsonls
        FROM {table}
        WHERE session_id = $1 AND iteration = $2
    """, session_id, iteration)

    if not row:
        return None

    return SessionCheckpoint(
        session_id=row["session_id"],
        iteration=row["iteration"],
        timestamp=row["timestamp"].isoformat() if row["timestamp"] else "",
        question_id=row["question_id"],
        forecast=json.loads(row["forecast"]) if isinstance(row["forecast"], str) else row["forecast"],
        main_conversation_jsonl=row["main_conversation_jsonl"],
        subagent_jsonls=json.loads(row["subagent_jsonls"]) if isinstance(row["subagent_jsonls"], str) else row["subagent_jsonls"],
    )


async def restore_checkpoint_to_filesystem(
    checkpoint: SessionCheckpoint,
    target_dir: Optional[Path] = None,
) -> Path:
    """
    Restore checkpoint files to Claude's projects directory for replay.

    This writes the JSONL files back to disk so they can be used with
    resume=session_id and fork_session=True.

    Args:
        checkpoint: The checkpoint to restore
        target_dir: Optional target directory. If None, creates a replay-<id> directory

    Returns:
        Path to the restored project directory
    """
    if target_dir is None:
        # Create a unique replay directory to avoid conflicts
        target_dir = Path.home() / ".claude" / "projects" / f"replay-{checkpoint.session_id[:8]}"

    target_dir.mkdir(parents=True, exist_ok=True)

    # Write main conversation
    main_file = target_dir / f"{checkpoint.session_id}.jsonl"
    main_file.write_text(checkpoint.main_conversation_jsonl)

    # Write subagent files
    for agent_id, content in checkpoint.subagent_jsonls.items():
        agent_file = target_dir / f"agent-{agent_id}.jsonl"
        agent_file.write_text(content)

    return target_dir


def load_checkpoint_from_file(
    checkpoint_dir: Path,
) -> SessionCheckpoint:
    """
    Load a checkpoint from local files.

    Args:
        checkpoint_dir: Directory containing the checkpoint files (e.g., iter_1/)

    Returns:
        SessionCheckpoint with content loaded

    Raises:
        ValueError: If no session file found
    """
    # Find the main session file (not agent-*.jsonl)
    session_files = [
        f for f in checkpoint_dir.glob("*.jsonl")
        if not f.name.startswith("agent-")
    ]

    if not session_files:
        raise ValueError(f"No session file found in {checkpoint_dir}")

    main_file = session_files[0]
    session_id = main_file.stem

    # Load main content
    main_content = main_file.read_text()

    # Load subagent files
    subagent_contents = {}
    for agent_file in checkpoint_dir.glob("agent-*.jsonl"):
        agent_id = agent_file.stem.replace("agent-", "")
        subagent_contents[agent_id] = agent_file.read_text()

    # Try to load metadata for additional info
    metadata_file = checkpoint_dir.parent / "metadata.json"
    metadata = {}
    if metadata_file.exists():
        try:
            all_metadata = json.loads(metadata_file.read_text())
            for m in all_metadata:
                if m.get("session_id") == session_id:
                    metadata = m
                    break
        except (json.JSONDecodeError, KeyError):
            pass

    # Extract iteration from directory name (iter_1 -> 1)
    iteration = 0
    if checkpoint_dir.name.startswith("iter_"):
        try:
            iteration = int(checkpoint_dir.name.replace("iter_", ""))
        except ValueError:
            pass

    return SessionCheckpoint(
        session_id=session_id,
        iteration=metadata.get("iteration", iteration),
        timestamp=metadata.get("timestamp", ""),
        question_id=metadata.get("question_id", 0),
        forecast=metadata.get("forecast", {}),
        main_conversation_path=main_file,
        subagent_paths=list(checkpoint_dir.glob("agent-*.jsonl")),
        main_conversation_jsonl=main_content,
        subagent_jsonls=subagent_contents,
    )


def cleanup_replay_directory(session_id: str) -> bool:
    """
    Clean up a replay directory after use.

    Args:
        session_id: The session ID (used to find replay-<id> directory)

    Returns:
        True if directory was removed, False if not found
    """
    replay_dir = Path.home() / ".claude" / "projects" / f"replay-{session_id[:8]}"

    if replay_dir.exists():
        shutil.rmtree(replay_dir)
        return True

    return False


def save_conversation_logs(
    session_id: str,
    output_dir: Path,
) -> dict[str, Path]:
    """
    Save readable conversation logs for the main agent and all subagents.

    Extracts the conversation from JSONL session files and converts to
    human-readable markdown format.

    Args:
        session_id: The Claude session ID
        output_dir: Directory to save the logs to

    Returns:
        Dict mapping agent names to their log file paths
    """
    project_dir = find_session_directory(session_id)
    if not project_dir:
        print(f"[Logs] Session {session_id[:8]}... not found")
        return {}

    # Create logs directory
    logs_dir = output_dir / "conversation_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    saved_logs = {}

    # Process main session file
    main_file = project_dir / f"{session_id}.jsonl"
    if main_file.exists():
        log_path = logs_dir / "main_agent.md"
        _convert_jsonl_to_markdown(main_file, log_path, "Main Orchestrator Agent")
        saved_logs["main_agent"] = log_path

    # Process all subagent files
    for agent_file in sorted(project_dir.glob("agent-*.jsonl")):
        agent_id = agent_file.stem.replace("agent-", "")
        log_path = logs_dir / f"subagent_{agent_id}.md"
        _convert_jsonl_to_markdown(agent_file, log_path, f"Subagent {agent_id}")
        saved_logs[f"subagent_{agent_id}"] = log_path

    if saved_logs:
        print(f"[Logs] Saved {len(saved_logs)} conversation logs to {logs_dir}")

    return saved_logs


def _convert_jsonl_to_markdown(
    jsonl_path: Path,
    output_path: Path,
    title: str,
) -> None:
    """
    Convert a JSONL session file to readable markdown.

    Args:
        jsonl_path: Path to the JSONL file
        output_path: Path to write the markdown file
        title: Title for the markdown document
    """
    lines = []
    lines.append(f"# {title}\n")
    lines.append(f"Session file: `{jsonl_path.name}`\n")
    lines.append("---\n")

    try:
        with open(jsonl_path, 'r') as f:
            for line_num, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                    formatted = _format_jsonl_entry(entry, line_num)
                    if formatted:
                        lines.append(formatted)
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        lines.append(f"\n**Error reading file:** {e}\n")

    output_path.write_text("\n".join(lines))


def _format_jsonl_entry(entry: dict, line_num: int) -> str:
    """
    Format a single JSONL entry as markdown.

    Args:
        entry: Parsed JSON entry from the session file
        line_num: Line number in the file

    Returns:
        Formatted markdown string
    """
    entry_type = entry.get("type", "unknown")

    # Skip queue operations and other internal entries
    if entry_type in ["queue-operation", "summary"]:
        return ""

    # User messages (including tool results)
    if entry_type == "user":
        message = entry.get("message", {})
        content = message.get("content", "")

        # Check if it's a tool result
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict):
                    if item.get("type") == "tool_result":
                        tool_id = item.get("tool_use_id", "")[:8]
                        result_content = item.get("content", "")
                        # Truncate long results
                        if isinstance(result_content, str) and len(result_content) > 2000:
                            result_content = result_content[:2000] + "\n... (truncated)"
                        elif isinstance(result_content, list):
                            # Handle list of text blocks
                            texts = []
                            for block in result_content:
                                if isinstance(block, dict) and "text" in block:
                                    texts.append(block["text"])
                            result_content = "\n".join(texts)
                            if len(result_content) > 2000:
                                result_content = result_content[:2000] + "\n... (truncated)"
                        parts.append(f"### 📥 Tool Result `{tool_id}...`\n```\n{result_content}\n```\n")
                    elif item.get("type") == "text":
                        text = item.get("text", "")
                        if text.strip():
                            parts.append(f"### 👤 User\n{text}\n")
            return "\n".join(parts)
        elif isinstance(content, str) and content.strip():
            return f"### 👤 User\n{content}\n"
        return ""

    # Assistant messages
    if entry_type == "assistant":
        message = entry.get("message", {})
        content = message.get("content", [])

        parts = []
        for item in content if isinstance(content, list) else [content]:
            if isinstance(item, dict):
                if item.get("type") == "text":
                    text = item.get("text", "")
                    if text.strip():
                        parts.append(f"### 🤖 Assistant\n{text}\n")
                elif item.get("type") == "tool_use":
                    tool_name = item.get("name", "unknown")
                    tool_id = item.get("id", "")[:8]
                    tool_input = item.get("input", {})
                    # Format input nicely
                    if isinstance(tool_input, dict):
                        input_str = json.dumps(tool_input, indent=2)
                        if len(input_str) > 1000:
                            input_str = input_str[:1000] + "\n... (truncated)"
                    else:
                        input_str = str(tool_input)
                    parts.append(f"### 🔧 Tool Call: `{tool_name}` `{tool_id}...`\n```json\n{input_str}\n```\n")
            elif isinstance(item, str) and item.strip():
                parts.append(f"### 🤖 Assistant\n{item}\n")

        return "\n".join(parts)

    return ""
