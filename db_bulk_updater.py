"""
PostgreSQL Bulk Update Tool
===========================

Streamlit app for updating multiple tables across multiple databases.

FEATURES:
- Test database connections before execution
- Select multiple databases and tables
- Define updates for each table (applies to ALL selected DBs with that table)
- Preview SQL queries before execution
- View current values (before) and compare with new values (after)
- Dry-run mode for safety
- Transaction support (rollback on error)
"""

import streamlit as st
import psycopg2
from psycopg2 import sql
from typing import Dict, List, Any
import json

# Page configuration
st.set_page_config(
    page_title="PostgreSQL Bulk Updater",
    page_icon="🔄",
    layout="wide"
)

st.title("🔄 PostgreSQL Bulk Update Tool")

# Initialize session state
if 'targets' not in st.session_state:
    st.session_state.targets = {}
if 'table_updates' not in st.session_state:
    st.session_state.table_updates = {}
if 'results' not in st.session_state:
    st.session_state.results = []

# Sidebar - Database Connection Config
st.sidebar.header("📊 Database Connection")
db_host = st.sidebar.text_input("Host", value="localhost")
db_port = st.sidebar.text_input("Port", value="5432")
db_user = st.sidebar.text_input("Username", value="postgres")
db_password = st.sidebar.text_input("Password", type="password")

st.sidebar.divider()

# Test Connection Button
if st.sidebar.button("🔌 Test Connection", type="primary", use_container_width=True):
    if not st.session_state.targets:
        st.sidebar.warning("⚠️ No target databases selected")
    else:
        with st.sidebar:
            with st.spinner("Testing connections..."):
                connection_results = []

                for db_name in st.session_state.targets.keys():
                    try:
                        conn = psycopg2.connect(
                            host=db_host,
                            port=db_port,
                            database=db_name,
                            user=db_user,
                            password=db_password,
                            connect_timeout=5
                        )
                        conn.close()
                        connection_results.append({
                            'db': db_name,
                            'status': 'success',
                            'message': '✅ Connected'
                        })
                    except Exception as e:
                        connection_results.append({
                            'db': db_name,
                            'status': 'error',
                            'message': f'❌ Failed: {str(e)}'
                        })

                # Display results
                st.sidebar.write("**Connection Test Results:**")
                for result in connection_results:
                    if result['status'] == 'success':
                        st.sidebar.success(f"{result['db']}: {result['message']}")
                    else:
                        st.sidebar.error(f"{result['db']}: {result['message']}")

# Main content
tab1, tab2, tab3, tab4 = st.tabs(["📋 Select Targets", "✏️ Define Updates", "🔍 Preview", "▶️ Execute"])

# TAB 1: Select Targets
with tab1:
    st.header("Step 1: Select Databases and Tables")

    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Add Database & Tables")
        db_name = st.text_input("Database Name", key="db_input")
        tables_input = st.text_area(
            "Table Names (one per line)",
            help="Enter table names, one per line",
            key="tables_input"
        )

        if st.button("➕ Add to Targets", type="primary"):
            if db_name and tables_input:
                tables = [t.strip() for t in tables_input.split('\n') if t.strip()]
                st.session_state.targets[db_name] = tables
                st.success(f"Added {db_name} with {len(tables)} table(s)")
                st.rerun()

    with col2:
        st.subheader("Current Targets")
        if st.session_state.targets:
            for db, tables in st.session_state.targets.items():
                with st.expander(f"🗄️ {db} ({len(tables)} tables)", expanded=True):
                    for table in tables:
                        col_a, col_b = st.columns([4, 1])
                        col_a.write(f"- {table}")
                        if col_b.button("🗑️", key=f"del_{db}_{table}"):
                            st.session_state.targets[db].remove(table)
                            if not st.session_state.targets[db]:
                                del st.session_state.targets[db]
                            st.rerun()
        else:
            st.info("No targets selected yet. Add databases and tables on the left.")

        if st.session_state.targets:
            if st.button("🗑️ Clear All Targets", type="secondary"):
                st.session_state.targets = {}
                st.rerun()

# TAB 2: Define Updates
with tab2:
    st.header("Step 2: Define Updates for Each Table")

    # Get unique table names across all databases
    unique_tables = set()
    for tables in st.session_state.targets.values():
        unique_tables.update(tables)

    if not unique_tables:
        st.warning("⚠️ Please select targets in Step 1 first")
    else:
        st.info(f"📝 Define updates for {len(unique_tables)} unique table(s). These will apply to ALL databases that have this table.")

        for table in sorted(unique_tables):
            with st.expander(f"📄 Table: {table}", expanded=True):
                # Show which DBs have this table
                dbs_with_table = [db for db, tables in st.session_state.targets.items() if table in tables]
                st.caption(f"Will update in: {', '.join(dbs_with_table)}")

                # Initialize if not exists
                if table not in st.session_state.table_updates:
                    st.session_state.table_updates[table] = []

                # Show existing updates
                for idx, update in enumerate(st.session_state.table_updates[table]):
                    col1, col2, col3 = st.columns([2, 2, 1])
                    with col1:
                        st.write("**SET:**")
                        st.json(update['set'])
                    with col2:
                        st.write("**WHERE:**")
                        st.json(update['where'])
                    with col3:
                        st.write("")
                        st.write("")
                        if st.button("🗑️", key=f"del_update_{table}_{idx}"):
                            st.session_state.table_updates[table].pop(idx)
                            st.rerun()

                # Add new update
                st.write("**Add New Update:**")
                col1, col2 = st.columns(2)

                with col1:
                    st.write("SET (JSON format)")
                    set_json = st.text_area(
                        "Columns to update",
                        value='{"column_name": "new_value"}',
                        key=f"set_{table}",
                        height=100
                    )

                with col2:
                    st.write("WHERE (JSON format)")
                    where_json = st.text_area(
                        "Conditions",
                        value='{"key_column": "key_value"}',
                        key=f"where_{table}",
                        height=100
                    )

                if st.button(f"➕ Add Update for {table}", key=f"add_{table}"):
                    try:
                        set_dict = json.loads(set_json)
                        where_dict = json.loads(where_json)
                        st.session_state.table_updates[table].append({
                            'set': set_dict,
                            'where': where_dict
                        })
                        st.success("Update added!")
                        st.rerun()
                    except json.JSONDecodeError as e:
                        st.error(f"Invalid JSON: {e}")

# TAB 3: Preview
with tab3:
    st.header("Step 3: Preview SQL Queries & Current Values")

    if not st.session_state.targets or not st.session_state.table_updates:
        st.warning("⚠️ Please complete Steps 1 and 2 first")
    else:
        # Generate preview
        preview_queries = []

        for db_name, tables in st.session_state.targets.items():
            st.subheader(f"🗄️ Database: {db_name}")

            for table in tables:
                if table in st.session_state.table_updates:
                    st.write(f"**Table: {table}**")

                    for update in st.session_state.table_updates[table]:
                        # Build SQL query
                        set_clause = ", ".join([f"{k} = '{v}'" for k, v in update['set'].items()])
                        where_clause = " AND ".join([f"{k} = '{v}'" for k, v in update['where'].items()])
                        query = f"UPDATE {table} SET {set_clause} WHERE {where_clause};"

                        st.code(query, language="sql")
                        preview_queries.append({
                            'db': db_name,
                            'table': table,
                            'query': query,
                            'update': update
                        })
                else:
                    st.warning(f"No updates defined for table: {table}")

            st.divider()

        st.info(f"📊 Total queries to execute: {len(preview_queries)}")

        # Store in session state for execution
        st.session_state.preview_queries = preview_queries

        st.divider()

        # Fetch Current Values Button
        if st.button("🔍 Fetch Current Values", type="primary", use_container_width=True):
            with st.spinner("Fetching current values from databases..."):
                st.session_state.current_values = []
                connections = {}

                try:
                    for query_info in preview_queries:
                        db_name = query_info['db']
                        table = query_info['table']
                        update = query_info['update']

                        try:
                            # Get or create connection
                            if db_name not in connections:
                                connections[db_name] = psycopg2.connect(
                                    host=db_host,
                                    port=db_port,
                                    database=db_name,
                                    user=db_user,
                                    password=db_password
                                )

                            conn = connections[db_name]
                            cursor = conn.cursor()

                            # Get all columns that will be affected (SET columns + WHERE columns)
                            columns_to_fetch = list(update['set'].keys()) + list(update['where'].keys())
                            columns_str = ", ".join(columns_to_fetch)

                            # Build SELECT query
                            where_clause = " AND ".join([f"{k} = '{v}'" for k, v in update['where'].items()])
                            select_query = f"SELECT {columns_str} FROM {table} WHERE {where_clause};"

                            cursor.execute(select_query)
                            rows = cursor.fetchall()

                            st.session_state.current_values.append({
                                'db': db_name,
                                'table': table,
                                'update': update,
                                'columns': columns_to_fetch,
                                'current_rows': rows,
                                'status': 'success'
                            })

                        except Exception as e:
                            st.session_state.current_values.append({
                                'db': db_name,
                                'table': table,
                                'update': update,
                                'status': 'error',
                                'error_message': str(e)
                            })

                finally:
                    # Close all connections
                    for conn in connections.values():
                        conn.close()

                st.success("✅ Current values fetched!")
                st.rerun()

        # Display Current Values
        if hasattr(st.session_state, 'current_values') and st.session_state.current_values:
            st.divider()
            st.subheader("📋 Current Values (Before Update)")

            for value_info in st.session_state.current_values:
                if value_info['status'] == 'error':
                    st.error(f"❌ {value_info['db']}.{value_info['table']}: {value_info['error_message']}")
                    continue

                with st.expander(f"🗄️ {value_info['db']}.{value_info['table']}", expanded=True):
                    update = value_info['update']
                    columns = value_info['columns']
                    current_rows = value_info['current_rows']

                    if not current_rows:
                        st.warning("⚠️ No rows match the WHERE condition")
                    else:
                        st.info(f"Found {len(current_rows)} row(s) matching the condition")

                        # Create before/after comparison
                        st.write("**Before → After Comparison:**")

                        for row in current_rows:
                            col1, col2 = st.columns(2)

                            with col1:
                                st.write("**CURRENT (BEFORE):**")
                                current_data = {}
                                for idx, col_name in enumerate(columns):
                                    current_data[col_name] = row[idx]
                                st.json(current_data, expanded=True)

                            with col2:
                                st.write("**AFTER UPDATE:**")
                                after_data = current_data.copy()
                                # Update with new values
                                for set_col, set_val in update['set'].items():
                                    after_data[set_col] = set_val
                                st.json(after_data, expanded=True)

                            st.divider()

# TAB 4: Execute
with tab4:
    st.header("Step 4: Execute Updates")

    if not hasattr(st.session_state, 'preview_queries'):
        st.warning("⚠️ Please preview queries in Step 3 first")
    else:
        col1, col2 = st.columns(2)

        with col1:
            dry_run = st.checkbox("🔒 Dry Run (Don't commit changes)", value=True)

        with col2:
            auto_rollback = st.checkbox("↩️ Auto-rollback on error", value=True)

        st.divider()

        if st.button("▶️ Execute All Updates", type="primary", use_container_width=True):
            st.session_state.results = []
            progress_bar = st.progress(0)
            status_text = st.empty()

            total_queries = len(st.session_state.preview_queries)
            connections = {}

            try:
                # Execute queries
                for idx, query_info in enumerate(st.session_state.preview_queries):
                    db_name = query_info['db']
                    query = query_info['query']

                    status_text.text(f"Processing {idx+1}/{total_queries}: {db_name}.{query_info['table']}")

                    try:
                        # Get or create connection
                        if db_name not in connections:
                            connections[db_name] = psycopg2.connect(
                                host=db_host,
                                port=db_port,
                                database=db_name,
                                user=db_user,
                                password=db_password
                            )

                        conn = connections[db_name]
                        cursor = conn.cursor()

                        # Execute query
                        cursor.execute(query)
                        rows_affected = cursor.rowcount

                        result = {
                            'db': db_name,
                            'table': query_info['table'],
                            'query': query,
                            'status': 'success',
                            'rows_affected': rows_affected,
                            'message': f"✅ Updated {rows_affected} row(s)"
                        }

                        if dry_run:
                            conn.rollback()
                            result['message'] += " (DRY RUN - rolled back)"
                        else:
                            conn.commit()

                        st.session_state.results.append(result)

                    except Exception as e:
                        result = {
                            'db': db_name,
                            'table': query_info['table'],
                            'query': query,
                            'status': 'error',
                            'rows_affected': 0,
                            'message': f"❌ Error: {str(e)}"
                        }
                        st.session_state.results.append(result)

                        if auto_rollback and db_name in connections:
                            connections[db_name].rollback()

                    progress_bar.progress((idx + 1) / total_queries)

                status_text.text("✅ Execution complete!")

            finally:
                # Close all connections
                for conn in connections.values():
                    conn.close()

        # Show results
        if st.session_state.results:
            st.divider()
            st.subheader("📊 Execution Results")

            success_count = sum(1 for r in st.session_state.results if r['status'] == 'success')
            error_count = sum(1 for r in st.session_state.results if r['status'] == 'error')

            col1, col2, col3 = st.columns(3)
            col1.metric("Total", len(st.session_state.results))
            col2.metric("Success", success_count)
            col3.metric("Errors", error_count)

            for result in st.session_state.results:
                if result['status'] == 'success':
                    st.success(f"{result['db']}.{result['table']}: {result['message']}")
                else:
                    st.error(f"{result['db']}.{result['table']}: {result['message']}")

                with st.expander("Show Query"):
                    st.code(result['query'], language="sql")

# Footer
st.divider()
st.caption("💡 Tip: Always test with Dry Run enabled first!")