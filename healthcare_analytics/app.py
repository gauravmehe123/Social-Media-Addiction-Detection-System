import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go

# --- Page Configuration ---
st.set_page_config(
    page_title="Healthcare Analytics Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS for Aesthetics ---
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #f8f9fa;
    }
    
    /* Metrics styling */
    div[data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: 600;
        color: #1f77b4;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #2c3e50;
        font-family: 'Inter', sans-serif;
    }
</style>
""", unsafe_allow_html=True)

# --- Data Loading Function ---
@st.cache_data
def load_data(query):
    conn = sqlite3.connect("healthcare.db")
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

# --- Main App ---
st.title("🏥 Hospital Admissions & Outcomes Dashboard")
st.markdown("Interactive analytics on patient admissions, demographics, and treatment costs.")

# --- Sidebar Filters ---
st.sidebar.header("Filters")
# Fetch departments for filter
dept_query = "SELECT DISTINCT department FROM admissions ORDER BY department"
departments_df = load_data(dept_query)
department_list = ["All"] + departments_df['department'].tolist()
selected_department = st.sidebar.selectbox("Select Department", department_list)

# --- Base Query Modifications ---
if selected_department == "All":
    dept_filter = ""
else:
    dept_filter = f"WHERE a.department = '{selected_department}'"
    
if selected_department == "All":
    dept_filter_where = ""
else:
    dept_filter_where = f"WHERE department = '{selected_department}'"


# --- Key Metrics ---
st.markdown("### 📊 Key Performance Indicators")
col1, col2, col3, col4 = st.columns(4)

# Total Patients
query_total_patients = "SELECT COUNT(DISTINCT patient_id) as total FROM patients"
total_patients = load_data(query_total_patients)['total'].iloc[0]

# Total Admissions (Filtered)
query_total_admissions = f"SELECT COUNT(*) as total FROM admissions {dept_filter_where}"
total_admissions = load_data(query_total_admissions)['total'].iloc[0]

# Average Length of Stay
query_avg_los = f"SELECT AVG(julianday(discharge_date) - julianday(admission_date)) as avg_los FROM admissions {dept_filter_where}"
avg_los = load_data(query_avg_los)['avg_los'].iloc[0]

# Average Treatment Cost
query_avg_cost = f"SELECT AVG(treatment_cost) as avg_cost FROM admissions {dept_filter_where}"
avg_cost = load_data(query_avg_cost)['avg_cost'].iloc[0]

with col1:
    st.metric("Total Unique Patients", f"{total_patients:,}")
with col2:
    st.metric("Total Admissions", f"{total_admissions:,}")
with col3:
    st.metric("Avg. Length of Stay", f"{avg_los:.1f} Days" if pd.notnull(avg_los) else "N/A")
with col4:
    st.metric("Avg. Treatment Cost", f"${avg_cost:,.2f}" if pd.notnull(avg_cost) else "N/A")

st.markdown("---")

# --- Charts Section ---
col1, col2 = st.columns(2)

with col1:
    st.markdown("### Admissions Over Time")
    query_admissions_time = f"""
        SELECT strftime('%Y-%m', admission_date) as month, COUNT(*) as admissions_count
        FROM admissions
        {dept_filter_where}
        GROUP BY month
        ORDER BY month
    """
    df_admissions_time = load_data(query_admissions_time)
    if not df_admissions_time.empty:
        fig_time = px.line(df_admissions_time, x='month', y='admissions_count', 
                           title='Monthly Admissions',
                           labels={'month': 'Month', 'admissions_count': 'Number of Admissions'},
                           line_shape='spline', markers=True,
                           color_discrete_sequence=['#1f77b4'])
        fig_time.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_time, use_container_width=True)
    else:
        st.info("No data available for the selected filters.")

with col2:
    st.markdown("### Patient Demographics (Age & Gender)")
    query_demographics = f"""
        SELECT p.age, p.gender 
        FROM patients p
        JOIN admissions a ON p.patient_id = a.patient_id
        {dept_filter}
    """
    df_demographics = load_data(query_demographics)
    
    if not df_demographics.empty:
        # Create age bins
        bins = [0, 18, 30, 45, 60, 75, 100]
        labels = ['0-18', '19-30', '31-45', '46-60', '61-75', '76+']
        df_demographics['age_group'] = pd.cut(df_demographics['age'], bins=bins, labels=labels, right=False)
        
        df_demo_grouped = df_demographics.groupby(['age_group', 'gender']).size().reset_index(name='count')
        
        fig_demo = px.bar(df_demo_grouped, x='age_group', y='count', color='gender', barmode='group',
                          title='Age Distribution by Gender',
                          labels={'age_group': 'Age Group', 'count': 'Number of Patients', 'gender': 'Gender'},
                          color_discrete_map={'Male': '#2ca02c', 'Female': '#ff7f0e'})
        fig_demo.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_demo, use_container_width=True)
    else:
         st.info("No data available for the selected filters.")

st.markdown("---")
st.markdown("### Department Analysis")

col3, col4 = st.columns(2)

with col3:
    # Admissions by Department
    if selected_department == "All":
        query_dept_count = "SELECT department, COUNT(*) as count FROM admissions GROUP BY department ORDER BY count DESC"
        df_dept_count = load_data(query_dept_count)
        fig_dept = px.pie(df_dept_count, values='count', names='department', 
                          title='Admissions by Department', hole=0.4,
                          color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig_dept, use_container_width=True)
    else:
        # If a specific department is selected, show Top Diagnoses in that department
        st.markdown(f"**Top Diagnoses in {selected_department}**")
        query_diag = f"SELECT diagnosis, COUNT(*) as count FROM admissions WHERE department = '{selected_department}' GROUP BY diagnosis ORDER BY count DESC LIMIT 5"
        df_diag = load_data(query_diag)
        fig_diag = px.bar(df_diag, x='count', y='diagnosis', orientation='h',
                          title=f'Top Diagnoses in {selected_department}',
                          labels={'count': 'Number of Cases', 'diagnosis': 'Diagnosis'},
                          color='count', color_continuous_scale='Blues')
        fig_diag.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_diag, use_container_width=True)


with col4:
    # Average Cost by Department
    query_cost_dept = f"""
        SELECT department, AVG(treatment_cost) as avg_cost 
        FROM admissions 
        {dept_filter_where}
        GROUP BY department 
        ORDER BY avg_cost DESC
    """
    df_cost_dept = load_data(query_cost_dept)
    fig_cost = px.bar(df_cost_dept, x='department', y='avg_cost', 
                      title='Average Treatment Cost by Department' if selected_department == "All" else f'Average Cost in {selected_department}',
                      labels={'department': 'Department', 'avg_cost': 'Avg Cost ($)'},
                      color='avg_cost', color_continuous_scale='Reds')
    fig_cost.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig_cost, use_container_width=True)

# --- Data Table ---
st.markdown("---")
st.markdown("### Recent Admissions Data")
query_recent = f"""
    SELECT a.admission_id, p.patient_id, p.age, p.gender, a.admission_date, a.diagnosis, a.department, a.treatment_cost
    FROM admissions a
    JOIN patients p ON a.patient_id = p.patient_id
    {dept_filter}
    ORDER BY a.admission_date DESC
    LIMIT 100
"""
df_recent = load_data(query_recent)
st.dataframe(df_recent, use_container_width=True)

