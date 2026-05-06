import streamlit as st
from auth import require_auth
from services import norm
import pandas as pd
from io import BytesIO
import xlsxwriter
import os
from database import execute_query_fetch

require_auth()

st.title("Approval Payment Check / Internet Banking")


def set_ui_approval_payment_check_or_internet_banking(st):
    st.selectbox(
        "Company",
        ["ASI", "ARBI"],
        key="company_apc"
    )

    st.date_input("Payment Date", key="payment_date_apc")

    st.selectbox(
        "Pilihan",
        ["CHECK", "INTERNET BANKING"],
        key="pilihan_apc"
    )
    df = pd.DataFrame({
        "No PV(PE/JE)": [""],
        "Bank Account": [""]
    })
    columns_config = {
        "No PV(PE/JE)": st.column_config.TextColumn(
            "No PV(PE/JE)",
            required=True
        ),
        "Bank Account": st.column_config.TextColumn(
            "Bank Account",
            required=False
        ),
    }
    if str(st.session_state.pilihan_apc).lower() == 'check':
        st.text_input("No Check", key="no_check")
        df = pd.DataFrame({
            "No PV(PE/JE)": [""]
        })
        columns_config = {
            "No PV(PE/JE)": st.column_config.TextColumn(
                "No PV(PE/JE)",
                required=True
            )
        }

    data_editor = st.data_editor(
        df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config=columns_config
    )

    if st.button("Submit"):
        with st.spinner("Processing...⏳"):
            if st.session_state.pilihan_apc == 'CHECK':
                print(data_editor)
                print("data editor check\n")
                submit_form(data_editor)
            else:
                print(data_editor)
                print("data editor\n")
                submit_form_internet_banking(data_editor)


def submit_form(data_editor):
    rows = data_editor.to_dict("records")

    rows = [
        x for x in rows
        if str(x["No PV(PE/JE)"]).strip() != ""
    ]

    if not rows:
        st.warning("Isi data dulu bro")
        return

    detail = []
    total = 0
    no = 1
    bank_name = ""

    docs = [
        row["No PV(PE/JE)"]
        for row in rows
    ]

    query = f"""
        SELECT
            voucher_no,
            voucher_type,
            account,
            debit_in_account_currency,
            credit_in_account_currency
        FROM `tabGL Entry`
        WHERE voucher_no in ({', '.join(['%s'] * len(docs))})
    """

    result = execute_query_fetch(
        query=query,
        params=tuple(docs),
        company=st.session_state.company_apc
    )
    pe_docs = []
    je_docs = []

    for r in result:
        voucher_no = (r.get("voucher_no") or "").strip()
        voucher_type = (r.get("voucher_type") or "").strip()
        if voucher_type.lower() == "payment entry":
            if r.get("voucher_no") not in pe_docs:
                pe_docs.append(voucher_no)
        elif voucher_type.lower() == "journal entry":
            if r.get("voucher_no") not in je_docs:
                je_docs.append(voucher_no)
    
    if pe_docs:
        query = f"""
        SELECT 
            pe.remarks as description,
            pe.name as voucher_no,
            pe.total_allocated_amount as amount,
            pe.party_bank_account
        FROM `tabPayment Entry` as pe
        WHERE pe.name in ({', '.join(['%s'] * len(pe_docs))}) 
        """
        result_query = execute_query_fetch(
            query=query,
            params=tuple(pe_docs),
            company=st.session_state.company_apc
        )
        for res in result_query:
            bank_name = res['party_bank_account']
            detail.append({
                "No": no,
                "Voucher No": res['voucher_no'],
                "Voucher Type": "PE",
                "Description": res["description"],
                "Amount": res["amount"],
            })
            no+=1
    if je_docs:
        query = f"""
        SELECT
            je.user_remark as description,
            je.name as voucher_no,
            je.bill_no,
            je.pay_to_recd_from,
            jea.account as bank_account,
            jea.credit_in_account_currency as total_credit,
            jea.debit_in_account_currency as total_debit
        FROM `tabJournal Entry` as je
        left join `tabJournal Entry Account` as jea on je.name = jea.parent
        left join `tabAccount` as ac on jea.account = ac.name
        WHERE je.name in ({', '.join(['%s'] * len(je_docs))}) 
        and ac.account_type = 'Bank'
        """
        result_query = execute_query_fetch(
            query=query,
            params=tuple(je_docs),
            company=st.session_state.company_apc
        )
        for res in result_query:
            bank_name = res['bank_account'].split(" - ")[1]
            amount = float(res['total_debit']) if float(res['total_debit']) != 0 else float(res['total_credit'])
            detail.append({
                "No":no,
                "Voucher No":res["voucher_no"],
                "Voucher Type":"JE",
                "Description":res["description"],
                "Amount":amount
            })
            no+=1
    if not detail:
        st.warning("Data tidak ditemukan bro")
        return
    
    for d in detail:
        total += d['Amount']

    df_show = pd.DataFrame(detail)

    st.subheader("Preview Data")
    st.dataframe(df_show, use_container_width=True)

    file = generate_excel(
        bank_name=bank_name,
        detail=detail,
        total=total
    )

    st.download_button(
        "Download Excel",
        file,
        file_name="approval_payment.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


def generate_excel(bank_name, detail, total):
    output = BytesIO()

    workbook = xlsxwriter.Workbook(output, {"in_memory": True})
    ws = workbook.add_worksheet("Approval Payment")
    bold = workbook.add_format({"bold": True})

    title = workbook.add_format({
        "bold": True,
        "font_size": 16,
        "align": "center",
        "valign": "vcenter"
    })

    yellow = workbook.add_format({
        "bg_color": "#FFF200",
        "border": 1
    })

    blue_header = workbook.add_format({
        "bold": True,
        "bg_color": "#5B9BD5",
        "color": "white",
        "align": "center",
        "border": 1
    })

    border = workbook.add_format({"border": 1})

    money = workbook.add_format({
        "border": 1,
        "num_format": '#,##0'
    })

    center = workbook.add_format({
        "align": "center",
        "border": 1
    })

    ws.set_column("A:A", 6)
    ws.set_column("B:B", 50)
    ws.set_column("C:C", 15)
    ws.set_column("D:D", 20)

    logo_path = "assets/aladdin.png"

    if os.path.exists(logo_path):
        ws.insert_image(
            "A1",
            logo_path,
            {
                "x_scale": 0.5,
                "y_scale": 0.5,
                "x_offset": 5,
                "y_offset": 5
            }
        )
    # ws.write("D5", "Payment Date", yellow)
    payment_date = st.session_state.payment_date_apc.strftime("%A, %B %-d, %Y")
    ws.write("D6", payment_date)

    ws.merge_range("A8:D8", "APPROVAL PAYMENT", title)

    ws.write("A10", "Bank Name")
    ws.write("B10", bank_name)

    tanggal = st.session_state.payment_date_apc

    formatted_short = tanggal.strftime("%b %Y")

    ws.write("A11", "Payment")
    ws.write("B11", f"Kliring Cek for {formatted_short}")

    ws.write("A12", "Total Amount")
    ws.write("B12", f"IDR {total}", bold)

    ws.write("A13", "No. Cek")
    ws.write("B13", st.session_state.no_check)

    ws.write("A14", "Payment Date")
    ws.write("B14", str(st.session_state.payment_date_apc))
    start = 16
    headers = ["No", "Description", "Amount", "No PV"]

    for col, h in enumerate(headers):
        ws.write(start, col, h, blue_header)

    row_excel = start + 1

    for row in detail:
        ws.write(row_excel, 0, row["No"], border)
        ws.write(row_excel, 1, row["Description"], border)
        ws.write(row_excel, 2, row["Amount"], money)
        ws.write(row_excel, 3, row["Voucher No"], border)
        row_excel += 1
    sign = row_excel + 4

    sign_headers = [
        "Prepared by",
        "Checked by",
        "Approved by",
        "Acknowledged by"
    ]

    sign_names = [
        "Finance Team",
        "FIN ASS MGR/FIN MGR",
        "Silvia Cindy",
        "Lenny Marlyna W."
    ]

    for i in range(4):
        ws.write(sign, i, sign_headers[i], center)
        ws.write(sign + 4, i, sign_names[i], center)

    workbook.close()
    output.seek(0)
    return output

def submit_form_internet_banking(data_editor):
    rows = data_editor.to_dict("records")

    rows = [
        x for x in rows
        if str(x["No PV(PE/JE)"]).strip() != ""
    ]

    if not rows:
        st.warning("Isi data dulu bro")
        return

    def pick_bank(voucher_no, default):
        user_val = user_bank_map.get(voucher_no)
        if user_val and str(user_val).strip():
            return user_val
        return default

    user_bank_map = {
        str(row["No PV(PE/JE)"]).strip(): row.get("Bank Account")
        for row in rows
    }

    docs = list({row["No PV(PE/JE)"] for row in rows})

    detail = []
    total = 0
    no = 1
    bank_name = ""

    query = f"""
        SELECT voucher_no, voucher_type
        FROM `tabGL Entry`
        WHERE voucher_no in ({', '.join(['%s'] * len(docs))})
    """

    result = execute_query_fetch(
        query=query,
        params=tuple(docs),
        company=st.session_state.company_apc
    )

    pe_docs = set()
    je_docs = set()

    for r in result:
        vt = (r.get("voucher_type") or "").strip().lower()
        vn = (r.get("voucher_no") or "").strip()

        if vt == "payment entry":
            pe_docs.add(vn)
        elif vt == "journal entry":
            je_docs.add(vn)

    if pe_docs:
        q_pe = f"""
            SELECT 
                pe.name,
                pe.party,
                pe.party_name,
                pe.party_bank_account,
                pe.paid_amount,
                per.reference_name
            FROM `tabPayment Entry` pe
            LEFT JOIN `tabPayment Entry Reference` per 
                ON per.parent = pe.name AND per.idx = 1
            WHERE pe.name in ({', '.join(['%s'] * len(pe_docs))})
        """

        pe_result = execute_query_fetch(
            query=q_pe,
            params=tuple(pe_docs),
            company=st.session_state.company_apc
        )

        pi_names = list({
            x.get("reference_name")
            for x in pe_result
            if x.get("reference_name")
        })

        pi_map = {}

        if pi_names:
            q_pi = f"""
                SELECT 
                    pi.name,
                    sup.supplier_group,
                    pii.item_name
                FROM `tabPurchase Invoice` pi
                LEFT JOIN `tabSupplier` sup ON pi.supplier = sup.name
                LEFT JOIN `tabPurchase Invoice Item` pii 
                    ON pii.parent = pi.name AND pii.idx = 1
                WHERE pi.name in ({', '.join(['%s'] * len(pi_names))})
            """

            pi_result = execute_query_fetch(
                query=q_pi,
                params=tuple(pi_names),
                company=st.session_state.company_apc
            )

            for pi in pi_result:
                pi_map[pi["name"]] = pi

        for pe in pe_result:
            pi = pi_map.get(pe.get("reference_name"), {})

            if "nontrade" in str(pi.get("supplier_group", "")).lower():
                description = pi.get("item_name", "")
            else:
                description = f"PEMBELIAN BARANG DAGANG {pe.get('party_name','')}"

            voucher_no = pe.get("name", "")
            bank_account = pick_bank(voucher_no, pe.get("party_bank_account", ""))

            detail.append({
                "No": no,
                "Beneficiary Name": pe.get("party_name", ""),
                "Remark": pe.get("party_name", ""),
                "Amount": float(pe.get("paid_amount") or 0),
                "Beneficiary Bank Account": bank_account,
                "Description": description,
                "No Voucher": voucher_no,
                "Paid From": bank_account,
                "Desc": "",
                "Column1": ""
            })

            bank_name = bank_account
            total += float(pe.get("paid_amount") or 0)
            no += 1

    if je_docs:
        q_je = f"""
        SELECT
            je.user_remark as description,
            je.name,
            je.bill_no,
            je.pay_to_recd_from,
            jea.account as bank_account,
            jea.credit_in_account_currency as total_credit,
            jea.debit_in_account_currency as total_debit
        FROM `tabJournal Entry` as je
        left join `tabJournal Entry Account` as jea on je.name = jea.parent
        left join `tabAccount` as ac on jea.account = ac.name
        WHERE je.name in ({', '.join(['%s'] * len(je_docs))}) 
        and ac.account_type = 'Bank'
        """

        je_result = execute_query_fetch(
            query=q_je,
            params=tuple(je_docs),
            company=st.session_state.company_apc
        )

        for je in je_result:
            amount = float(je.get("total_debit") or 0)
            if amount == 0:
                amount = float(je.get("total_credit") or 0)

            voucher_no = je.get("name", "")
            je_bank_account = je.get("bank_account", "").split(" - ")[1]
            bank_account = pick_bank(voucher_no, je_bank_account)

            detail.append({
                "No": no,
                "Beneficiary Name": je.get("pay_to_recd_from", ""),
                "Remark": je.get("pay_to_recd_from", ""),
                "Amount": amount,
                "Beneficiary Bank Account": je.get("bill_no",""),
                "Description": je.get("user_remark", ""),
                "No Voucher": voucher_no,
                "Paid From": bank_account,
                "Desc": "",
                "Column1": ""
            })

            bank_name = bank_account
            total += amount
            no += 1

    if not detail:
        st.warning("Data tidak ditemukan bro")
        return

    df_show = pd.DataFrame(detail)

    st.subheader("Preview Data")
    st.dataframe(df_show, use_container_width=True)

    file = generate_excel_internet_banking(
        bank_name=bank_name,
        detail=detail,
        total=total
    )

    st.download_button(
        "Download Excel",
        file,
        file_name="internet_banking.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


def generate_excel_internet_banking(bank_name, detail, total):
    output = BytesIO()

    workbook = xlsxwriter.Workbook(output, {"in_memory": True})
    ws = workbook.add_worksheet("Internet Banking")

    bold = workbook.add_format({"bold": True})

    title = workbook.add_format({
        "bold": True,
        "font_size": 16,
        "align": "center",
        "valign": "vcenter"
    })

    yellow = workbook.add_format({
        "bg_color": "#FFF200",
        "border": 1
    })

    blue_header = workbook.add_format({
        "bold": True,
        "bg_color": "#5B9BD5",
        "color": "white",
        "align": "center",
        "border": 1
    })

    border = workbook.add_format({"border": 1})

    money = workbook.add_format({
        "border": 1,
        "num_format": "#,##0"
    })

    center = workbook.add_format({
        "align": "center",
        "border": 1
    })

    logo_path = "assets/aladdin.png"

    if os.path.exists(logo_path):
        ws.insert_image(
            "A1",
            logo_path,
            {
                "x_scale": 0.5,
                "y_scale": 0.5,
                "x_offset": 5,
                "y_offset": 5
            }
        )

    ws.set_column("A:I", 22)

    payment_date = st.session_state.payment_date_apc.strftime(
        "%A, %B %-d, %Y"
    )

    bulan = st.session_state.payment_date_apc.strftime("%B %Y")

    # kanan atas
    # ws.write("H2", "Payment Date", yellow)
    ws.write("H3", payment_date)

    # title
    ws.merge_range(
        "A8:I8",
        f"Internet Banking for {bulan}",
        title
    )

    # info header
    ws.write("A10", "Bank Name")
    ws.write("B10", bank_name)

    tanggal = st.session_state.payment_date_apc

    formatted_short = tanggal.strftime("%b %Y")
    ws.write("A11", "Payment")
    ws.write("B11", f"Internet Banking For {formatted_short}")

    ws.write("A12", "Total Amount")
    ws.write("B12", f"IDR {total:,.0f}", bold)

    ws.write("A13", "Payment Date")
    ws.write("B13", payment_date)

    # table
    start = 15

    headers = [
        "Beneficiary Name",
        "Remark",
        "Amount",
        "Beneficiary Bank Account",
        "Description",
        "No Voucher",
        "Paid From",
        "Desc.",
        "Column1"
    ]

    for col, h in enumerate(headers):
        ws.write(start, col, h, blue_header)

    row_excel = start + 1

    for row in detail:
        ws.write(row_excel, 0, row["Beneficiary Name"], border)
        ws.write(row_excel, 1, row["Remark"], border)
        ws.write(row_excel, 2, row["Amount"], money)
        ws.write(row_excel, 3, row["Beneficiary Bank Account"], border)
        ws.write(row_excel, 4, row["Description"], border)
        ws.write(row_excel, 5, row["No Voucher"], border)
        ws.write(row_excel, 6, row["Paid From"], border)
        ws.write(row_excel, 7, row["Desc"], border)
        ws.write(row_excel, 8, row["Column1"], border)
        row_excel += 1

    # tanda tangan
    sign = row_excel + 4

    sign_headers = [
        "Prepared by",
        "Checked by",
        "Approved by",
        "Acknowledged by"
    ]

    sign_names = [
        "Finance Team",
        "FIN ASS MGR/FIN MGR",
        "Silvia Cindy",
        "Lenny Marlyna W."
    ]

    for i in range(4):
        ws.write(sign, i, sign_headers[i], center)
        ws.write(sign + 4, i, sign_names[i], center)

    workbook.close()
    output.seek(0)
    return output

set_ui_approval_payment_check_or_internet_banking(st)