
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables (same as main.py)
env_path = Path(__file__).parent.parent.parent / "env" / "local.env"
if env_path.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    loaded = False
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            print(f"Loaded environment from: {env_path} (encoding: {encoding})")
            loaded = True
            break
        except (UnicodeDecodeError, UnicodeError, OSError):
            continue
    
    if not loaded:
        print(f"Warning: Could not load {env_path}")

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.postgres import engine
from sqlalchemy import text

def check_connections():
    """Check current PostgreSQL connections"""
    try:
        with engine.connect() as conn:
            # Check max connections
            result = conn.execute(text("SHOW max_connections;"))
            max_conn = result.scalar()
            print(f"Max connections: {max_conn}")
            
            # Check current connections
            result = conn.execute(text("""
                SELECT count(*) 
                FROM pg_stat_activity 
                WHERE datname = current_database();
            """))
            current_conn = result.scalar()
            print(f"Current connections: {current_conn}")
            
            # Check idle connections
            result = conn.execute(text("""
                SELECT count(*) 
                FROM pg_stat_activity 
                WHERE datname = current_database() 
                AND state = 'idle';
            """))
            idle_conn = result.scalar()
            print(f"Idle connections: {idle_conn}")
            
            # List all connections
            result = conn.execute(text("""
                SELECT pid, usename, application_name, state, query_start, state_change
                FROM pg_stat_activity 
                WHERE datname = current_database()
                ORDER BY state_change DESC;
            """))
            
            print("\nAll connections:")
            print("-" * 80)
            for row in result:
                print(f"PID: {row[0]}, User: {row[1]}, App: {row[2]}, State: {row[3]}")
            
            return {
                "max": max_conn,
                "current": current_conn,
                "idle": idle_conn
            }
    except Exception as e:
        print(f"Error checking connections: {e}")
        return None

def kill_idle_connections():
    """Kill idle connections (use with caution)"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT pg_terminate_backend(pid)
                FROM pg_stat_activity 
                WHERE datname = current_database() 
                AND state = 'idle'
                AND pid <> pg_backend_pid();
            """))
            killed = result.rowcount
            conn.commit()
            print(f"Killed {killed} idle connections")
            return killed
    except Exception as e:
        print(f"Error killing connections: {e}")
        return 0

if __name__ == "__main__":
    print("=" * 80)
    print("PostgreSQL Connection Status")
    print("=" * 80)
    
    stats = check_connections()
    
    if stats:
        print("\n" + "=" * 80)
        if stats["idle"] > 10:
            print(f"Warning: {stats['idle']} idle connections found!")
            response = input("Kill idle connections? (y/n): ")
            if response.lower() == 'y':
                kill_idle_connections()
        else:
            print("Connection status looks good.")

