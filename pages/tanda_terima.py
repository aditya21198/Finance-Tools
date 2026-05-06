import streamlit as st
from auth import require_auth
import pandas as pd
from io import BytesIO
from database import execute_query_fetch
from services import norm

require_auth()
st.title("Tanda Terima")


def set_ui_tanda_terima(st):
    df = pd.DataFrame({
        "No PV(PI/JE)": [""],
        "Type": [""]
    })

    st.selectbox(
        "TYPE",
        ["AP","AR"],
        key="tt_type"    
    )

    st.selectbox(
        "Company",
        ["ASI", "ARBI"],
        key="company"
    )

    st.selectbox(
        "Pilihan",
        ["KAE", "SALES OFFLINE", "SUPPLY CHAIN", "ACCOUNTING"],
        key="pilihan"
    )
    
    st.text_input('No. TT',key='no_tt')

    for label in ["PIC Fin", "PIC Receive", "Tanggal Serah Terima"]:
        if label == "Tanggal Serah Terima":
            st.date_input(label, key=norm(label))
        else:
            st.text_input(label, key=norm(label))

    data_editor = st.data_editor(
        df,
        num_rows="dynamic",
        hide_index=True,
        column_config={
            "No PV(PI/JE)": st.column_config.TextColumn("No PV(PI/JE)"),
            "Type": st.column_config.SelectboxColumn(
                "Type",
                options=["PI", "JE"]
            )
        },
    )

    if st.button("Submit"):
        submit_form(data_editor)


def submit_form(data_editor):
    result = get_data(data_editor, st.session_state.company)
    header = {
        "pilihan":st.session_state.pilihan,
        "no_tt":st.session_state.no_tt,
        "pic_fin":st.session_state.pic_fin,
        "pic_receive":st.session_state.pic_receive,
        "tanggal_serah_terima":st.session_state.tanggal_serah_terima,
    }

    if not result:
        st.warning("Tidak ada data ditemukan")
        return

    rows = []

    for no, res in enumerate(result, start=1):
        keterangan = ""
        if "nontrade" in str(res.get("supplier_group","")).lower():
            keterangan = str(res.get("item_name",""))
        else:
            keterangan = f"PEMBELIAN BARANG DAGANG {res.get('supplier_name')}"
        rows.append({
            "No": no,
            "No. Invoice": res.get("bill_no"),
            "Nama Supplier": res.get("supplier_name"),
            "Nominal": res.get("base_grand_total"),
            "No PI/JE": res.get("name"),
            "No PO": "",
            "Type": st.session_state["pilihan"],
            "Trading Term": "",
            "PIC FIN": st.session_state["pic_fin"],
            "PIC RECEIVE": st.session_state["pic_receive"],
            "Tanggal": str(st.session_state["tanggal_serah_terima"]),
            "Keterangan": keterangan
        })

    df_show = pd.DataFrame(rows)

    st.subheader("Hasil Data")
    st.dataframe(df_show, use_container_width=True)

    excel_file = generate_excel(header,df_show)

    st.download_button(
        label="Download Excel",
        data=excel_file,
        file_name="tanda_terima.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


def generate_excel(header, df):
    output = BytesIO()

    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Tanda Terima", startrow=7, index=False)

        workbook = writer.book
        worksheet = writer.sheets["Tanda Terima"]

        title_format = workbook.add_format({
            "bold": True,
            "font_size": 16
        })

        sub_title = workbook.add_format({
            "bold": True,
            "font_size": 14
        })

        header_format = workbook.add_format({
            "bold": True,
            "align": "center",
            "valign": "vcenter",
            "border": 1,
            "bg_color": "#FFFF00"
        })

        cell_format = workbook.add_format({
            "border": 1
        })

        money_format = workbook.add_format({
            "border": 1,
            "num_format": "#,##0"
        })

        center_bold = workbook.add_format({
            "bold": True,
            "align": "center"
        })

        center_text = workbook.add_format({
            "align": "center"
        })

        worksheet.write("A1", f"TANDA TERIMA {header.get('pilihan','')}", title_format)
        worksheet.write("A2", f"No. {header.get('no_tt','')}", sub_title)

        # worksheet.write("C1", "Pilihan")
        # worksheet.write("D1", header.get("pilihan", ""))
        # worksheet.write("C2", "No.")
        # worksheet.write("D2", "")
        # worksheet.write("C3", "PIC FIN")
        # worksheet.write("D3", header.get("pic_fin", ""))
        # worksheet.write("C4", "PIC RECEIVED")
        # worksheet.write("D4", header.get("pic_receive", ""))
        # worksheet.write("C5", "Tgl Serah Terima Dokumen")
        # worksheet.write("D5", str(header.get("tanggal_serah_terima", "")))

        for col_num, value in enumerate(df.columns):
            worksheet.write(7, col_num, value, header_format)

        for row in range(len(df)):
            for col in range(len(df.columns)):
                val = df.iloc[row, col]

                if df.columns[col] == "Nominal":
                    worksheet.write(row + 8, col, val, money_format)
                else:
                    worksheet.write(row + 8, col, val, cell_format)

        sign_row = 8 + len(df) + 3

        worksheet.write(sign_row, 1, "Sender", center_bold)
        worksheet.write(sign_row, 2, "Receiver", center_bold)
        worksheet.write(sign_row, 3, "Back to Finance", center_bold)
        worksheet.write(sign_row, 4, "Receiver", center_bold)

        worksheet.write(
            sign_row + 4, 1,
            f'({header.get("pic_fin", "")})',
            center_text
        )

        worksheet.write(
            sign_row + 4, 2,
            f'({header.get("pic_receive", "")})',
            center_text
        )

        worksheet.write(
            sign_row + 4, 3,
            f'({header.get("pic_fin", "")})',
            center_text
        )

        worksheet.write(
            sign_row + 4, 4,
            '(FIN ASS MGR/FIN MGR)',
            center_text
        )

        worksheet.set_column("A:A", 5)
        worksheet.set_column("B:B", 20)
        worksheet.set_column("C:C", 35)
        worksheet.set_column("D:D", 15)
        worksheet.set_column("E:E", 18)
        worksheet.set_column("F:F", 12)
        worksheet.set_column("G:G", 18)
        worksheet.set_column("H:L", 22)

    output.seek(0)
    return output


def get_data(data_editor, company):
    data = data_editor.to_dict(orient="records")
    result = []

    pi_docs = [
        row["No PV(PI/JE)"]
        for row in data
        if row["Type"] == "PI"
    ]
    je_docs = [
        row["No PV(PI/JE)"]
        for row in data
        if row["Type"] == "JE"
    ]

    if pi_docs:
        query = f"""
            SELECT
                pi.bill_no,
                pi.supplier_name,
                pi.base_grand_total,
                pi.name,
                pii.item_code,
                pii.item_name,
                sup.supplier_group
            FROM `tabPurchase Invoice` pi
            LEFT JOIN `tabPurchase Invoice Item` pii 
                ON pii.parent = pi.name AND pii.idx = 1
            LEFT JOIN `tabSupplier` sup 
                ON pi.supplier = sup.name
            WHERE pi.name IN ({', '.join(['%s'] * len(pi_docs))})
        """

        rows = execute_query_fetch(
            query=query,
            params=tuple(pi_docs),
            company=company
        )

        result.extend(rows)

    return result


set_ui_tanda_terima(st)


