import streamlit as st
import pandas as pd
from datetime import datetime, date
import os

st.set_page_config(page_title="My Money", layout="wide")
FILE = "money_data.xlsx"

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if not st.session_state.logged_in:
    st.title("💰 MY MONEY TRACKER")
    pwd = st.text_input("Enter Password", type="password")
    if st.button("Login"):
        if pwd == "money123":
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Wrong password")
    st.stop()

def load(sheet):
    if os.path.exists(FILE):
        try: return pd.read_excel(FILE, sheet_name=sheet)
        except: return pd.DataFrame()
    return pd.DataFrame()

def save(sheet, df):
    if os.path.exists(FILE):
        with pd.ExcelWriter(FILE, engine="openpyxl", mode="a", if_sheet_exists="replace") as w:
            df.to_excel(w, sheet_name=sheet, index=False)
    else:
        with pd.ExcelWriter(FILE, engine="openpyxl") as w:
            df.to_excel(w, sheet_name=sheet, index=False)

income_df = load("Income")
expense_df = load("Expenses")
goal_df = load("Goal")

st.sidebar.title("💰 MY MONEY")
st.sidebar.write("Welcome, Boss!")
if st.sidebar.button("Logout"):
    st.session_state.logged_in = False; st.rerun()

menu = st.sidebar.radio("Navigation", ["🏠 Home / Dashboard", "💰 Add Income", "💸 Add Expense", "🎯 Savings Goal", "📊 Report", "📅 Daily Report", "📁 View All Data"])

total_inc = income_df["Amount KES"].sum() if "Amount KES" in income_df.columns and len(income_df)>0 else 0
total_exp = expense_df["Amount KES"].sum() if "Amount KES" in expense_df.columns and len(expense_df)>0 else 0
balance = total_inc - total_exp
goal_amt = goal_df["Target KES"].iloc[-1] if len(goal_df)>0 and "Target KES" in goal_df.columns else 0
goal_name = goal_df["Goal"].iloc[-1] if len(goal_df)>0 and "Goal" in goal_df.columns else "No Goal Yet"

if menu == "🏠 Home / Dashboard":
    st.title("🏠 Dashboard")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Income", f"{total_inc:,.0f} KES")
    c2.metric("Total Spent", f"{total_exp:,.0f} KES")
    c3.metric("Balance Left", f"{balance:,.0f} KES")
    c4.metric("Savings Goal", f"{goal_name} - {goal_amt:,.0f} KES")

    if goal_amt > 0:
        st.subheader(f"🎯 Goal: {goal_name}")
        pct = min(balance / goal_amt, 1.0) if goal_amt>0 else 0
        st.progress(pct)
        st.write(f"You have {balance:,.0f} / {goal_amt:,.0f} KES = {pct*100:.1f}% done")
        if balance >= goal_amt: st.success("🎉 GOAL REACHED! Well done Boss!")
        elif pct >= 0.5: st.info("Halfway there! Keep going.")
    
    st.subheader("📈 Income vs Expenses Per Day")
    if len(income_df)>0 or len(expense_df)>0:
        inc_list = []
        if len(income_df)>0:
            a = income_df.copy(); a["Date"] = pd.to_datetime(a["Date"]).dt.date; inc_list.append(a[["Date","Amount KES"]].rename(columns={"Amount KES":"Income"}))
        exp_list = []
        if len(expense_df)>0:
            b = expense_df.copy(); b["Date"] = pd.to_datetime(b["Date"]).dt.date; exp_list.append(b[["Date","Amount KES"]].rename(columns={"Amount KES":"Expenses"}))
        inc_all = pd.concat(inc_list).groupby("Date")["Income"].sum().reset_index() if inc_list else pd.DataFrame(columns=["Date","Income"])
        exp_all = pd.concat(exp_list).groupby("Date")["Expenses"].sum().reset_index() if exp_list else pd.DataFrame(columns=["Date","Expenses"])
        if len(inc_all)>0 and len(exp_all)>0: m = pd.merge(inc_all, exp_all, on="Date", how="outer").fillna(0)
        elif len(inc_all)>0: m = inc_all; m["Expenses"] = 0
        else: m = exp_all; m["Income"] = 0
        m["Balance"] = m["Income"] - m["Expenses"]; m = m.sort_values("Date")
        st.bar_chart(m.set_index("Date")[["Income","Expenses"]])
        st.line_chart(m.set_index("Date")[["Balance"]])
        st.dataframe(m)

    st.subheader("💸 Where Did Money Go? - By Category")
    if len(expense_df)>0 and "Category" in expense_df.columns:
        st.bar_chart(expense_df.groupby("Category")["Amount KES"].sum())
    st.subheader("Recent Income"); st.dataframe(income_df.tail(10))
    st.subheader("Recent Expenses"); st.dataframe(expense_df.tail(10))

elif menu == "💰 Add Income":
    st.title("💰 Add Income")
    cat = st.selectbox("Source", ["Salary", "Side Hustle", "Business", "Gift", "Farm Sale", "Other"])
    item = st.text_input("Details e.g. December Salary")
    amt = st.number_input("Amount KES", min_value=0)
    if st.button("Save Income"):
        new = pd.DataFrame([{"Category": cat, "Item": item, "Amount KES": amt, "Date": datetime.now()}])
        save("Income", pd.concat([income_df, new], ignore_index=True)); st.success("Saved!"); st.rerun()
    st.dataframe(income_df)

elif menu == "💸 Add Expense":
    st.title("💸 Add Expense")
    cat = st.selectbox("Category", ["Food", "Rent", "Transport", "Airtime / Data", "School Fees", "Health", "Family", "Farm", "Other"])
    item = st.text_input("Details e.g. Lunch, Matatu")
    amt = st.number_input("Amount KES", min_value=0)
    if st.button("Save Expense"):
        new = pd.DataFrame([{"Category": cat, "Item": item, "Amount KES": amt, "Date": datetime.now()}])
        save("Expenses", pd.concat([expense_df, new], ignore_index=True)); st.success("Saved!"); st.rerun()
    st.dataframe(expense_df)

elif menu == "🎯 Savings Goal":
    st.title("🎯 Savings Goal")
    st.write(f"Current Goal: **{goal_name}** - {goal_amt:,.0f} KES | Your Balance: {balance:,.0f} KES")
    gname = st.text_input("Goal Name e.g. New Phone, School Fees, Land")
    gamt = st.number_input("Target Amount KES", min_value=0)
    if st.button("Set Goal"):
        new = pd.DataFrame([{"Goal": gname, "Target KES": gamt, "Date": datetime.now()}])
        save("Goal", pd.concat([goal_df, new], ignore_index=True)); st.success("Goal Saved!"); st.rerun()
    st.dataframe(goal_df)

elif menu == "📊 Report":
    st.title("📊 Report")
    st.metric("Income", f"{total_inc:,.0f} KES"); st.metric("Spent", f"{total_exp:,.0f} KES"); st.metric("Balance", f"{balance:,.0f} KES")
    st.write("Income"); st.dataframe(income_df)
    st.write("Expenses"); st.dataframe(expense_df)
    if os.path.exists(FILE):
        with open(FILE, "rb") as f: st.download_button("📥 Download Excel", f, file_name="money_data.xlsx")

elif menu == "📅 Daily Report":
    st.title("📅 Daily Report")
    st.write("Today:", str(date.today()))
    st.metric("Balance", f"{balance:,.0f} KES")
    st.write("Income"); st.dataframe(income_df)
    st.write("Expenses"); st.dataframe(expense_df)
    st.write("Goal"); st.dataframe(goal_df)

elif menu == "📁 View All Data":
    st.title("📁 View All Data")
    for name, df in [("Income", income_df), ("Expenses", expense_df), ("Goal", goal_df)]:
        st.subheader(name); st.dataframe(df)
    if os.path.exists(FILE):
        with open(FILE, "rb") as f: st.download_button("📥 Download Excel", f, file_name="money_data.xlsx")


        