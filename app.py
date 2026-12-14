
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from modules.db import initialize_supabase
from modules.auth import (
    register_user,
    login_user,
    logout_user,
)

st.set_page_config(
    page_title="AI Sales Intelligence System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- SESSION STATE ----------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

if "user" not in st.session_state:
    st.session_state.user = None


# ---------------- DATABASE ----------------

@st.cache_resource
def get_database():
    try:
        return initialize_supabase()
    except Exception as e:
        st.error(f"Database connection failed: {e}")
        return None


supabase = get_database()


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: white;
}
[data-testid="stSidebar"] {
    background-color: #171c28;
}
.metric-card {
    background: #1c2535;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #34415a;
}
h1, h2, h3 {
    color: #65b5ff;
}
</style>
""", unsafe_allow_html=True)


# ---------------- AUTHENTICATION ----------------

def authentication_page():

    st.title("📊 AI Sales Intelligence System")
    st.caption("Smart Business Analytics Platform")

    login_tab, register_tab = st.tabs(
        ["Login", "Create Account"]
    )

    with login_tab:

        st.subheader("Welcome Back")

        email = st.text_input(
            "Email Address",
            key="login_email"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", use_container_width=True):

            if not email or not password:
                st.warning("Enter email and password.")

            else:
                try:
                    result = login_user(email, password)

                    if result:
                        st.session_state.logged_in = True
                        st.session_state.user = email
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error("Invalid login credentials.")

                except Exception as e:
                    st.error(f"Login failed: {e}")

    with register_tab:

        st.subheader("Create New Account")

        name = st.text_input("Full Name", key="reg_name")
        email = st.text_input("Email", key="reg_email")
        password = st.text_input(
            "Password",
            type="password",
            key="reg_password"
        )

        if st.button("Register", use_container_width=True):

            if not name or not email or not password:
                st.warning("Please fill all fields.")

            elif len(password) < 6:
                st.warning("Password must be at least 6 characters.")

            else:
                try:
                    result = register_user(name, email, password)

                    if result is not False:
                        st.success(
                            "Registration submitted. "
                            "Check your account if email verification is enabled."
                        )
                    else:
                        st.error("Registration failed.")

                except Exception as e:
                    st.error(f"Registration failed: {e}")


# ---------------- DATABASE HELPERS ----------------

def load_table(table):

    if supabase is None:
        return pd.DataFrame()

    try:
        response = (
            supabase.table(table)
            .select("*")
            .execute()
        )

        return pd.DataFrame(response.data or [])

    except Exception as e:
        st.warning(f"Could not load {table}: {e}")
        return pd.DataFrame()


def insert_record(table, data):

    if supabase is None:
        st.error("Database is not connected.")
        return False

    try:
        supabase.table(table).insert(data).execute()
        st.success("Record added successfully!")
        return True

    except Exception as e:
        st.error(f"Database error: {e}")
        return False


# ---------------- DASHBOARD ----------------

def dashboard():

    st.title("📊 Business Dashboard")
    st.write("Welcome to AI Sales Intelligence System.")

    customers = load_table("customers")
    products = load_table("products")
    sales = load_table("sales")

    revenue = 0

    if not sales.empty and "amount" in sales.columns:
        revenue = pd.to_numeric(
            sales["amount"], errors="coerce"
        ).fillna(0).sum()

    total_customers = len(customers)
    total_products = len(products)
    total_orders = len(sales)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Revenue", f"₹{revenue:,.2f}")
    c2.metric("Total Customers", total_customers)
    c3.metric("Total Products", total_products)
    c4.metric("Total Orders", total_orders)

    st.divider()

    st.subheader("Sales Overview")

    if not sales.empty and "amount" in sales.columns:

        chart_data = sales.copy()
        chart_data["amount"] = pd.to_numeric(
            chart_data["amount"], errors="coerce"
        )

        if "created_at" in chart_data.columns:
            chart_data["date"] = pd.to_datetime(
                chart_data["created_at"], errors="coerce"
            ).dt.date

            daily = (
                chart_data.groupby("date")["amount"]
                .sum()
                .reset_index()
            )

            fig = px.line(
                daily,
                x="date",
                y="amount",
                title="Sales Revenue Trend",
                markers=True
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("Add a created_at column to display sales trends.")

    else:
        st.info("No sales data available yet.")


# ---------------- CUSTOMER MANAGEMENT ----------------

def customer_management():

    st.title("👥 Customer Management")

    with st.form("customer_form"):

        name = st.text_input("Customer Name")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        city = st.text_input("City")

        submitted = st.form_submit_button("Add Customer")

        if submitted:

            if not name:
                st.warning("Customer name is required.")

            else:
                insert_record(
                    "customers",
                    {
                        "name": name,
                        "email": email,
                        "phone": phone,
                        "city": city
                    }
                )

    st.subheader("Customer Records")

    data = load_table("customers")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.info("No customer records found.")


# ---------------- PRODUCT MANAGEMENT ----------------

def product_management():

    st.title("📦 Product Management")

    with st.form("product_form"):

        name = st.text_input("Product Name")
        category = st.text_input("Category")
        price = st.number_input("Price", min_value=0.0)
        stock = st.number_input("Stock", min_value=0, step=1)

        submitted = st.form_submit_button("Add Product")

        if submitted:

            if not name:
                st.warning("Product name is required.")

            else:
                insert_record(
                    "products",
                    {
                        "name": name,
                        "category": category,
                        "price": price,
                        "stock": stock
                    }
                )

    st.subheader("Product Inventory")

    data = load_table("products")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.info("No products found.")


# ---------------- SALES MANAGEMENT ----------------

def sales_management():

    st.title("💰 Sales Management")

    with st.form("sales_form"):

        customer_id = st.text_input("Customer ID")
        product_id = st.text_input("Product ID")
        amount = st.number_input(
            "Sales Amount",
            min_value=0.0
        )

        payment_status = st.selectbox(
            "Payment Status",
            ["Paid", "Pending", "Failed"]
        )

        submitted = st.form_submit_button("Record Sale")

        if submitted:

            if not customer_id or not product_id:
                st.warning("Customer ID and Product ID are required.")

            else:
                insert_record(
                    "sales",
                    {
                        "customer_id": customer_id,
                        "product_id": product_id,
                        "amount": amount,
                        "payment_status": payment_status
                    }
                )

    st.subheader("Sales Records")

    data = load_table("sales")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.info("No sales records found.")


# ---------------- AI ANALYTICS ----------------

def ai_analytics():

    st.title("🤖 AI Sales Analytics")

    sales = load_table("sales")

    if sales.empty or "amount" not in sales.columns:
        st.info("Add sales records to generate analytics.")
        return

    sales["amount"] = pd.to_numeric(
        sales["amount"], errors="coerce"
    ).fillna(0)

    total = sales["amount"].sum()
    average = sales["amount"].mean()

    col1, col2 = st.columns(2)

    col1.metric("Total Sales", f"₹{total:,.2f}")
    col2.metric("Average Sale", f"₹{average:,.2f}")

    st.subheader("Business Insights")

    st.write(
        f"Your recorded revenue is ₹{total:,.2f}."
    )

    st.write(
        f"Average transaction value is ₹{average:,.2f}."
    )

    if len(sales) >= 2:
        st.info(
            "More sales history can help build reliable "
            "forecasting and customer segmentation models."
        )


# ---------------- REPORTS ----------------

def reports():

    st.title("📑 Reports & Downloads")

    table = st.selectbox(
        "Select Report",
        ["customers", "products", "sales"]
    )

    data = load_table(table)

    if not data.empty:

        st.dataframe(data, use_container_width=True)

        csv = data.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download CSV",
            csv,
            file_name=f"{table}_report.csv",
            mime="text/csv"
        )

        st.download_button(
            "Download Excel",
            data.to_excel(index=False),
            file_name=f"{table}_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    else:
        st.info("No report data available.")


# ---------------- MAIN APPLICATION ----------------

def main():

    if not st.session_state.logged_in:

        authentication_page()
        return

    with st.sidebar:

        st.title("🚀 AI Sales")

        st.write(
            f"Logged in: {st.session_state.user}"
        )

        st.divider()

        pages = [
            "Dashboard",
            "Customers",
            "Products",
            "Sales",
            "AI Analytics",
            "Reports"
        ]

        selected = st.radio(
            "Navigation",
            pages
        )

        st.divider()

        if st.button("Logout", use_container_width=True):

            try:
                logout_user()
            except Exception as e:
                st.warning(f"Logout warning: {e}")

            st.session_state.logged_in = False
            st.session_state.user = None
            st.rerun()

    if selected == "Dashboard":
        dashboard()

    elif selected == "Customers":
        customer_management()

    elif selected == "Products":
        product_management()

    elif selected == "Sales":
        sales_management()

    elif selected == "AI Analytics":
        ai_analytics()

    elif selected == "Reports":
        reports()


if __name__ == "__main__":
    main()
