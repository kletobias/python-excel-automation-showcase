# scripts/create_chat_exports_db.py
import os
import re
import sqlite3
import yaml


BASE_DIR = "outputs/markdown-chat-export-by-conversation/2025-08-18/"
DB_FILE  = "db/2025-08-18.db"


def create_database(db_file: str):
    """
    Creates (or opens) an SQLite database and ensures our FTS table is created.
    We use FTS5 so we can do full-text search in the conversation text and
    other columns as well.
    """
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Optionally enable the REGEXP function if you want to do `column REGEXP '...'`
    # We can create a Python function that implements re.search:
    def regexp(pattern, expression):
        return 1 if re.search(pattern, expression) else 0
    conn.create_function("REGEXP", 2, regexp)

    # Create a virtual FTS5 table.
    # You can add "UNINDEXED" if you don't want to index that column
    # for searching. For example, we often don't need to do text searches
    # on numeric columns like line_count or message_count, so those can be UNINDEXED.
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS conversations 
        USING fts5(
            title, 
            create_time, 
            update_time, 
            comments, 
            file_path, 
            conversation_text, 
            line_count UNINDEXED, 
            message_count UNINDEXED, 
            has_code_block UNINDEXED
        )
    """)
    
    conn.commit()
    return conn


def has_code_blocks(text: str) -> bool:
    """
    Checks for presence of triple backticks as a naive
    indicator of code blocks.
    """
    return "```" in text


def count_back_and_forth(text: str) -> int:
    """
    Counts how many "## User:" and "## ChatGPT:" headings appear.
    This can be used as a proxy for total messages in the conversation.
    """
    user_count = text.count("## User:")
    chatgpt_count = text.count("## ChatGPT:")
    return user_count + chatgpt_count


def count_lines(text: str) -> int:
    """
    Simple line count.
    """
    return len(text.splitlines())


def parse_front_matter_and_content(file_contents: str):
    """
    Given the full content of a Markdown file (with a YAML front matter),
    extract the YAML fields plus the conversation text.

    Returns a tuple: (metadata_dict, conversation_text)
    where metadata_dict is the parsed YAML front matter as a dict.
    """
    # Trim leading/trailing whitespace
    content = file_contents.strip()

    # We assume the YAML front matter is delimited by the first `---`
    # and the second `---`, e.g.:
    #
    # ---
    # title: ...
    # create_time: ...
    # ---
    # # conversation starts here
    #
    # If the file uses triple backticks with "markdown", we just ignore that
    # for the front matter parse. Usually the front matter is at the very top,
    # so let's do a quick parse:

    # Step 1: Identify front matter boundaries
    if not content.startswith("---"):
        # No front matter found, return empty dict, entire content is the conversation
        return {}, content

    # Find the second '---'
    # We'll do a quick naive approach:
    parts = content.split('---', 2)
    if len(parts) < 3:
        # There's not a well-formed second triple dash
        return {}, content
    
    # parts[1] should be the YAML front matter block,
    # parts[2] is the rest (conversation text).
    yaml_str = parts[1].strip()
    conversation_text = parts[2].strip()

    # Attempt to parse the YAML
    try:
        metadata_dict = yaml.safe_load(yaml_str)
        if metadata_dict is None:
            metadata_dict = {}
    except yaml.YAMLError:
        metadata_dict = {}

    return metadata_dict, conversation_text


def insert_record(
    cursor, 
    title, 
    create_time, 
    update_time, 
    comments, 
    file_path, 
    conversation_text, 
    line_count, 
    message_count, 
    has_code
):
    """
    Insert one record into the FTS table.
    """
    cursor.execute(
        """
        INSERT INTO conversations 
        (title, create_time, update_time, comments, file_path, conversation_text, line_count, message_count, has_code_block) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            title or "",
            create_time or "",
            update_time or "",
            comments or "",
            file_path or "",
            conversation_text or "",
            line_count,
            message_count,
            "1" if has_code else "0",
        )
    )


def ingest_markdown_files(base_dir: str, db_file: str):
    """
    Main driver function to walk the directory, parse each file, and insert it into the DB.
    """
    conn = create_database(db_file)
    cursor = conn.cursor()

    for root, dirs, files in os.walk(base_dir):
        for filename in files:
            if filename.lower().endswith(".md"):
                fullpath = os.path.join(root, filename)
                with open(fullpath, "r", encoding="utf-8") as f:
                    file_contents = f.read()

                # 1) Parse out front matter + conversation text
                metadata, conversation_text = parse_front_matter_and_content(file_contents)

                # 2) Extract needed fields from metadata
                title = metadata.get("title", "")
                create_time = metadata.get("create_time", "")
                update_time = metadata.get("update_time", "")
                comments = metadata.get("comments", "")
                md_file_path = metadata.get("file_path", "")  # or just fullpath if you prefer

                # 3) Compute extra columns
                line_count = count_lines(conversation_text)
                message_count = count_back_and_forth(conversation_text)
                code_flag = has_code_blocks(conversation_text)

                # 4) Insert into DB
                insert_record(
                    cursor,
                    title, 
                    create_time, 
                    update_time, 
                    comments, 
                    md_file_path,
                    conversation_text,
                    line_count,
                    message_count,
                    code_flag
                )

    conn.commit()
    conn.close()


def main():
    ingest_markdown_files(BASE_DIR, DB_FILE)

    print("Ingestion complete!")
    print(f"Database is available at: {DB_FILE}")


if __name__ == "__main__":
    main()
