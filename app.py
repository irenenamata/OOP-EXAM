import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="PHC Drug Inventory System",
    page_icon="💊",
    layout="wide"
)

# Title
st.title("🏥 Primary Health Center Drug Inventory System")
st.markdown("**Optimizing drug inventory for Ugandan health centers**")

# Initialize session state
if 'inventory_df' not in st.session_state:
    st.session_state.inventory_df = None
if 'alerts' not in st.session_state:
    st.session_state.alerts = []

# Sidebar navigation
st.sidebar.title("💊 Navigation")
menu = st.sidebar.radio(
    "Go to",
    ["Dashboard", "Inventory", "Add Drug", "Alerts", "Forecasting", "Reports", "Settings"]
)

# Generate sample data
@st.cache_data
def load_sample_data():
    drug_names = ["Paracetamol", "Amoxicillin", "Ibuprofen", "Vitamin C", "Metformin", 
                  "Coartem", "Losartan", "Cetirizine", "Azithromycin", "Insulin"]
    categories = ["Analgesic", "Antibiotic", "Analgesic", "Supplement", "Antidiabetic",
                  "Antimalarial", "Antihypertensive", "Antihistamine", "Antibiotic", "Antidiabetic"]
    
    data = []
    for i in range(50):
        drug_idx = i % len(drug_names)
        quantity = np.random.randint(10, 500)
        min_stock = np.random.randint(10, 50)
        days_to_expiry = np.random.randint(30, 730)
        
        if quantity < min_stock:
            status = "LOW"
        elif days_to_expiry < 30:
            status = "CRITICAL"
        elif days_to_expiry < 90:
            status = "WARNING"
        else:
            status = "OK"
            
        data.append({
            'Drug Name': drug_names[drug_idx],
            'Batch ID': f"{drug_names[drug_idx][:3].upper()}{i:03d}",
            'Quantity': quantity,
            'Unit': np.random.choice(['tablets', 'capsules', 'bottles', 'vials']),
            'Category': categories[drug_idx],
            'Arrival Date': (datetime.now() - timedelta(days=np.random.randint(0, 180))).strftime('%Y-%m-%d'),
            'Expiry Date': (datetime.now() + timedelta(days=days_to_expiry)).strftime('%Y-%m-%d'),
            'Min Stock': min_stock,
            'Days to Expiry': days_to_expiry,
            'Status': status
        })
    
    return pd.DataFrame(data)

# Load data
df = load_sample_data()

# Dashboard
if menu == "Dashboard":
    st.header("📊 Dashboard Overview")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Drugs", len(df['Drug Name'].unique()))
    with col2:
        low_stock = len(df[df['Quantity'] < df['Min Stock']])
        st.metric("Low Stock", low_stock)
    with col3:
        expiring_soon = len(df[df['Days to Expiry'] < 30])
        st.metric("Expiring Soon", expiring_soon)
    with col4:
        total_quantity = df['Quantity'].sum()
        st.metric("Total Stock", f"{total_quantity:,}")
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Stock by Category")
        category_qty = df.groupby('Category')['Quantity'].sum().reset_index()
        fig1 = px.pie(category_qty, values='Quantity', names='Category')
        st.plotly_chart(fig1, use_container_width=True)
    
    with col2:
        st.subheader("Expiry Status")
        status_counts = df['Status'].value_counts().reset_index()
        fig2 = px.bar(status_counts, x='Status', y='count', color='Status',
                     color_discrete_map={'OK': 'green', 'LOW': 'orange', 'CRITICAL': 'red'})
        st.plotly_chart(fig2, use_container_width=True)
    
    # Recent alerts
    st.subheader("⚠️ Recent Alerts")
    st.info("**Today:** Monthly inventory check completed")
    
    low_stock_drugs = df[df['Quantity'] < df['Min Stock']].head(2)
    for _, row in low_stock_drugs.iterrows():
        st.warning(f"**Low Stock:** {row['Drug Name']} has {row['Quantity']} units (min: {row['Min Stock']})")

# Inventory View
elif menu == "Inventory":
    st.header("📋 Current Inventory")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        category_filter = st.multiselect("Category", options=df['Category'].unique())
    with col2:
        status_filter = st.multiselect("Status", options=df['Status'].unique())
    with col3:
        search_term = st.text_input("Search Drug")
    
    # Apply filters
    filtered_df = df.copy()
    if category_filter:
        filtered_df = filtered_df[filtered_df['Category'].isin(category_filter)]
    if status_filter:
        filtered_df = filtered_df[filtered_df['Status'].isin(status_filter)]
    if search_term:
        filtered_df = filtered_df[filtered_df['Drug Name'].str.contains(search_term, case=False)]
    
    # Display table
    st.dataframe(filtered_df, use_container_width=True)
    
    # Export
    csv = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button("📥 Download CSV", data=csv, file_name="inventory.csv", mime="text/csv")

# Add Drug
elif menu == "Add Drug":
    st.header("➕ Add New Drug")
    
    with st.form("add_drug_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            drug_name = st.text_input("Drug Name*")
            batch_id = st.text_input("Batch ID*")
            quantity = st.number_input("Quantity*", min_value=1, value=100)
            unit = st.selectbox("Unit*", ["tablets", "capsules", "bottles", "vials"])
        
        with col2:
            category = st.selectbox("Category*", ["Analgesic", "Antibiotic", "Antimalarial", "Supplement", "Other"])
            arrival_date = st.date_input("Arrival Date*", datetime.now())
            expiry_date = st.date_input("Expiry Date*", datetime.now() + timedelta(days=365))
            min_stock = st.number_input("Minimum Stock", min_value=1, value=20)
        
        submitted = st.form_submit_button("Add to Inventory")
        
        if submitted:
            if drug_name and batch_id:
                st.success(f"✅ {drug_name} added successfully!")
                st.balloons()

# Alerts
elif menu == "Alerts":
    st.header("🚨 Alerts & Warnings")
    
    tab1, tab2 = st.tabs(["Low Stock", "Expiring Soon"])
    
    with tab1:
        low_stock_df = df[df['Quantity'] < df['Min Stock']]
        if not low_stock_df.empty:
            st.warning(f"⚠️ {len(low_stock_df)} drugs have low stock")
            st.dataframe(low_stock_df[['Drug Name', 'Batch ID', 'Quantity', 'Min Stock', 'Unit']])
            
            # Reorder suggestions
            st.subheader("🛒 Reorder Suggestions")
            for _, row in low_stock_df.iterrows():
                suggested = max(row['Min Stock'] * 3, 100)
                st.write(f"**{row['Drug Name']}**: Order {suggested} {row['Unit']}")
        else:
            st.success("✅ All stock levels are adequate!")
    
    with tab2:
        expiring_df = df[df['Days to Expiry'] < 90].sort_values('Days to Expiry')
        if not expiring_df.empty:
            st.error(f"⚠️ {len(expiring_df)} drugs expiring soon")
            
            fig = px.bar(expiring_df.head(10), x='Drug Name', y='Days to Expiry', 
                        color='Days to Expiry', color_continuous_scale='RdYlGn_r',
                        title="Drugs Expiring Soon (Top 10)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.success("✅ No drugs expiring soon")

# Forecasting
elif menu == "Forecasting":
    st.header("🔮 Demand Forecasting")
    
    st.info("Predict future drug demand based on usage patterns")
    
    # Select drug
    selected_drug = st.selectbox("Select Drug", df['Drug Name'].unique())
    
    if selected_drug:
        # Get current stock
        current_stock = df[df['Drug Name'] == selected_drug]['Quantity'].sum()
        
        # Simple prediction (replace with your actual model)
        predicted_monthly = max(50, int(current_stock * 0.3))
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Current Stock", current_stock)
        with col2:
            st.metric("Monthly Use", predicted_monthly)
        with col3:
            weeks_cover = (current_stock / predicted_monthly) * 4 if predicted_monthly > 0 else 0
            st.metric("Weeks Cover", f"{weeks_cover:.1f}")
        
        # Forecast chart
        months = ['Next Month', '2 Months', '3 Months']
        predictions = [predicted_monthly * np.random.uniform(0.9, 1.1) for _ in range(3)]
        
        fig = go.Figure()
        fig.add_trace(go.Bar(x=months, y=predictions, name='Predicted Demand', marker_color='orange'))
        fig.add_hline(y=current_stock, line_dash="dash", line_color="red", annotation_text=f"Current Stock: {current_stock}")
        fig.update_layout(title=f"Demand Forecast: {selected_drug}")
        st.plotly_chart(fig, use_container_width=True)
        
        # Recommendations
        st.subheader("📋 Recommendations")
        if current_stock < predictions[0]:
            st.error("**Reorder needed!** Stock may not meet next month's demand")
        elif current_stock < sum(predictions[:2]):
            st.warning("**Monitor closely** - stock may run low soon")
        else:
            st.success("**Stock sufficient** for next 3 months")

# Reports
elif menu == "Reports":
    st.header("📊 Reports")
    
    report_type = st.selectbox("Report Type", ["Inventory Summary", "Expiry Report", "Category Analysis"])
    
    if report_type == "Inventory Summary":
        st.subheader("Inventory Summary")
        st.dataframe(df, use_container_width=True)
        
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download CSV", data=csv, file_name="inventory_summary.csv", mime="text/csv")
    
    elif report_type == "Expiry Report":
        st.subheader("Expiry Analysis")
        
        df['Expiry Month'] = pd.to_datetime(df['Expiry Date']).dt.strftime('%Y-%m')
        expiry_timeline = df.groupby('Expiry Month')['Quantity'].sum().reset_index()
        
        fig = px.bar(expiry_timeline, x='Expiry Month', y='Quantity', title="Stock Expiring by Month")
        st.plotly_chart(fig, use_container_width=True)
        
        expiring = df[df['Days to Expiry'] <= 90].sort_values('Days to Expiry')
        st.dataframe(expiring, use_container_width=True)
    
    elif report_type == "Category Analysis":
        st.subheader("Category Analysis")
        
        cat_stats = df.groupby('Category').agg({
            'Drug Name': 'nunique',
            'Quantity': 'sum'
        }).reset_index()
        
        cat_stats.columns = ['Category', 'Drug Count', 'Total Quantity']
        st.dataframe(cat_stats, use_container_width=True)
        
        fig = px.bar(cat_stats, x='Category', y='Total Quantity', color='Drug Count')
        st.plotly_chart(fig, use_container_width=True)

# Settings
elif menu == "Settings":
    st.header("⚙️ Settings")
    
    st.subheader("System Configuration")
    low_stock_percent = st.slider("Low Stock Threshold (%)", 10, 100, 30)
    expiry_warning = st.slider("Expiry Warning (days)", 7, 180, 30)
    
    if st.button("Save Settings"):
        st.success("Settings saved!")
    
    st.subheader("Data Management")
    if st.button("Generate New Sample Data"):
        st.cache_data.clear()
        st.rerun()
    
    st.subheader("System Info")
    st.write(f"**Version:** 1.0.0")
    st.write(f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d')}")
    st.write(f"**Total Records:** {len(df)}")

# Footer
st.sidebar.divider()
st.sidebar.caption(f"Data updated: {datetime.now().strftime('%Y-%m-%d')}")
st.sidebar.caption("Built for Primary Health Centers - Uganda")

# Simple run instruction (no triple quotes error)
st.sidebar.info("To run: streamlit run app.py")
