
import io
import pandas as pd
import streamlit as st


def show_email_selector_ui(
    email_data,
    key="email_spreadsheet",
    group_info=None
):
    """
    Display records in an interactive spreadsheet.
    Allows selecting rows and downloading selected records.
    """

    if not email_data:
        st.info("No records available for spreadsheet.")
        return

    df = pd.DataFrame(email_data)

    if df.empty:
        st.info("No records available for spreadsheet.")
        return

    group_info = group_info or {}

    st.markdown("---")
    st.markdown("### 📊 Interactive Email / Backlink Spreadsheet")

    group_type = group_info.get("group_type", "Records")

    st.caption(
        f"Group: {group_type} | "
        f"Total Records: {len(df)}"
    )

    # Preserve original data and add selection column
    display_df = df.copy()

    if "Select" not in display_df.columns:
        display_df.insert(0, "Select", False)
    else:
        display_df["Select"] = False

    # Select all option
    select_all = st.checkbox(
        "Select All Records",
        key=f"{key}_select_all"
    )

    if select_all:
        display_df["Select"] = True

    # Interactive spreadsheet
    edited_df = st.data_editor(
        display_df,
        key=f"{key}_editor",
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        disabled=[
            col for col in display_df.columns
            if col != "Select"
        ],
        column_config={
            "Select": st.column_config.CheckboxColumn(
                "Select",
                help="Select records for export",
                default=False
            )
        }
    )

    # Selected records
    selected_df = edited_df[
        edited_df["Select"] == True
    ].drop(columns=["Select"])

    total_selected = len(selected_df)

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Records", len(df))
    col2.metric("Selected Records", total_selected)
    col3.metric(
        "Unselected Records",
        len(df) - total_selected
    )

    st.divider()

    if total_selected > 0:

        st.markdown("#### 📥 Export Selected Records")

        # CSV export
        csv_data = selected_df.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            label="📄 Download Selected CSV",
            data=csv_data,
            file_name="selected_records.csv",
            mime="text/csv",
            key=f"{key}_csv_download",
            use_container_width=True
        )

        # Excel export
        excel_buffer = io.BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            selected_df.to_excel(
                writer,
                index=False,
                sheet_name="Selected Records"
            )

            worksheet = writer.sheets["Selected Records"]
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

        st.download_button(
            label="📊 Download Selected Excel",
            data=excel_buffer.getvalue(),
            file_name="selected_records.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"{key}_excel_download",
            use_container_width=True
        )

        with st.expander("Preview Selected Records"):
            st.dataframe(
                selected_df,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("Select at least one row to enable export.")

    st.markdown("---")
