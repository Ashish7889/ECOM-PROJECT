"""
Export SQL query results to CSV file.

This script:
1. Connects to ecom.db
2. Executes query.sql
3. Exports results to joined_output.csv
4. Prints preview of results
"""

import sqlite3
import pandas as pd
import os


DB_NAME = 'ecom.db'
QUERY_FILE = 'query.sql'
OUTPUT_FILE = 'joined_output.csv'


def export_query_results():
    """Execute query and export to CSV."""
    print("=" * 60)
    print("Exporting Query Results")
    print("=" * 60)
    
    # Check if database exists
    if not os.path.exists(DB_NAME):
        raise FileNotFoundError(f"Database not found: {DB_NAME}. Please run ingest.py first.")
    
    # Check if query file exists
    if not os.path.exists(QUERY_FILE):
        raise FileNotFoundError(f"Query file not found: {QUERY_FILE}")
    
    # Read SQL query
    with open(QUERY_FILE, 'r') as f:
        query = f.read()
    
    # Connect to database and execute query
    conn = sqlite3.connect(DB_NAME)
    
    try:
        print(f"✓ Connected to {DB_NAME}")
        print(f"✓ Executing query from {QUERY_FILE}")
        
        # Execute query and load into DataFrame
        df = pd.read_sql_query(query, conn)
        
        # Export to CSV
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"✓ Exported {len(df)} rows to {OUTPUT_FILE}")
        
        # Print preview
        print("\n" + "=" * 60)
        print("Preview (first 5 rows):")
        print("=" * 60)
        print(df.head().to_string())
        
        print("\n" + "=" * 60)
        print(f"✓ Export complete! Output file: {OUTPUT_FILE}")
        print(f"  Total rows: {len(df)}")
        print(f"  Columns: {', '.join(df.columns)}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error during export: {e}")
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    export_query_results()

