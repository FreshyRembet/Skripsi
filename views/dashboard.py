
import streamlit as st
import pandas as pd
import plotly.express as px

def show_dashboard_page():
    if 'data' not in st.session_state:
        st.info("⚠️ Data belum dimuat. Silakan ke tab Upload.")
        return

    df = st.session_state['data']
    
    # --- DATA PREPARATION (Month Sorting Logic) ---
    if 'Category' not in df.columns:
        m_col = 'Month' if 'Month' in df.columns else None
        s_col = 'Service_Type' if 'Service_Type' in df.columns else None
        if m_col and s_col:
            df['Category'] = df[m_col].fillna(df[s_col]).fillna("Lainnya")
        elif m_col:
            df['Category'] = df[m_col].fillna("Lainnya")
        elif s_col:
            df['Category'] = df[s_col].fillna("Lainnya")
        else:
            df['Category'] = "Total"

    # Month Order Mapping
    month_order = {
        'Januari': 1, 'Februari': 2, 'Maret': 3, 'April': 4, 'Mei': 5, 'Juni': 6,
        'Juli': 7, 'Agustus': 8, 'September': 9, 'Oktober': 10, 'November': 11, 'Desember': 12,
        'January': 1, 'February': 2, 'March': 3, 'May': 5, 'June': 6,
        'July': 7, 'August': 8, 'October': 10, 'December': 12
    }

    # --- TOP FILTERS ---
    col_title, col_reset = st.columns([5, 1])
    with col_title:
        st.markdown("<h5 style='color: #94A3B8; margin-top: 10px;'>FILTER DATA</h5>", unsafe_allow_html=True)
    with col_reset:
        if st.button("🔄 Reset Filter", use_container_width=True):
            # Set all filter keys to their default values in session state
            st.session_state['f_year'] = []
            st.session_state['f_payer'] = []
            st.session_state['f_cat'] = []
            st.rerun()

    with st.container():
        f1, f2, f3 = st.columns([1, 2, 1])
        with f1:
            all_years = sorted(list(df['Year'].unique()), reverse=True)
            selected_years = st.multiselect("Tahun", all_years, key='f_year', label_visibility="collapsed", placeholder="Pilih Tahun...")
        with f2:
            payers = sorted(df['Payer'].unique().astype(str))
            selected_payers = st.multiselect("Payer", payers, key='f_payer', label_visibility="collapsed", placeholder="Pilih Payer...")
        with f3:
            # --- DYNAMIC CATEGORY FILTERING ---
            cat_source_df = df.copy()
            if selected_years:
                cat_source_df = cat_source_df[cat_source_df['Year'].isin(selected_years)]
                st.markdown(
                    f'<div style="font-size: 0.75rem; color: #00E5FF; margin-bottom: 5px;">'
                    f'✨ Kategori difilter untuk tahun: {", ".join(map(str, sorted(selected_years)))}'
                    f'</div>', 
                    unsafe_allow_html=True
                )
            
            raw_cats = sorted(cat_source_df['Category'].unique().astype(str))
            # Sort categories intelligently (months vs services)
            sorted_cats = sorted(raw_cats, key=lambda x: month_order.get(x, 100))
            
            # Prune selected categories that are no longer in the options list
            if 'f_cat' in st.session_state and st.session_state['f_cat']:
                current_selected_cats = st.session_state['f_cat']
                valid_selected_cats = [c for c in current_selected_cats if c in sorted_cats]
                if len(valid_selected_cats) != len(current_selected_cats):
                    st.session_state['f_cat'] = valid_selected_cats

            selected_categories = st.multiselect("Kategori", sorted_cats, key='f_cat', label_visibility="collapsed", placeholder="Pilih Kategori...")

    # --- FILTER LOGIC ---
    filtered_df = df.copy()
    if selected_years:
        filtered_df = filtered_df[filtered_df['Year'].isin(selected_years)]
    if selected_payers:
        filtered_df = filtered_df[filtered_df['Payer'].isin(selected_payers)]
    if selected_categories:
        filtered_df = filtered_df[filtered_df['Category'].isin(selected_categories)]

    # Store current filters for AI Chat
    st.session_state['current_filters'] = {
        'year': [int(y) for y in selected_years] if selected_years else "Semua Tahun",
        'payers': [str(p) for p in selected_payers],
        'categories': [str(c) for c in selected_categories]
    }

    if filtered_df.empty:
        st.warning("📭 Tidak ada data yang sesuai filter.")
        return

    # --- METRICS ---
    total_rev = filtered_df['Amount'].sum()
    total_payers = filtered_df['Payer'].nunique()
    year_label = ", ".join(map(str, sorted(selected_years))) if selected_years else "All Years"
    avg_div = filtered_df['Category'].nunique() if filtered_df['Category'].nunique() > 0 else 1
    
    c1, c2, c3 = st.columns(3)
    metrics = [
        ("Total Revenue", f"Rp {total_rev:,.0f}", f"📅 {year_label}", True),
        ("Active Payers", f"{total_payers}", "Partners Involved", False),
        ("Avg. per Category", f"Rp {(total_rev/avg_div):,.0f}", f"Across {avg_div} Categories", False)
    ]
    for col, (label, val, sub, glow) in zip([c1, c2, c3], metrics):
        color_style = "background: linear-gradient(to right, #00E5FF, #2979FF); -webkit-background-clip: text; -webkit-text-fill-color: transparent;" if glow else "color: #F8FAFC;"
        col.markdown(f'<div class="stMetric"><div style="font-size: 0.9rem; color: #94A3B8;">{label}</div><div style="font-size: 2.2rem; font-weight: 700; {color_style}">{val}</div><div style="color: #94A3B8; font-size: 0.8rem;">{sub}</div></div>', unsafe_allow_html=True)

    # --- CHARTS ---
    st.markdown("<br>", unsafe_allow_html=True)
    trend_data = filtered_df.groupby('Year')['Amount'].sum().reset_index().sort_values('Year')
    fig_trend = px.line(trend_data, x='Year', y='Amount', markers=True, template="plotly_dark", title=f"TOTAL REVENUE TREND")
    fig_trend.update_traces(line_color='#00E5FF', line_width=4)
    st.plotly_chart(fig_trend, use_container_width=True)

    cl, cr = st.columns(2)
    with cl:
        cat_summary = filtered_df.groupby('Category')['Amount'].sum().reset_index()
        # Apply month sorting to chart data
        cat_summary['sort_idx'] = cat_summary['Category'].map(lambda x: month_order.get(x, 100))
        cat_summary = cat_summary.sort_values('sort_idx')
        fig_cat = px.bar(cat_summary, x='Category', y='Amount', color='Category', template="plotly_dark", title="REVENUE BY CATEGORY")
        fig_cat.update_layout(showlegend=False)
        st.plotly_chart(fig_cat, use_container_width=True)

    with cr:
        p_data = filtered_df.groupby('Payer')['Amount'].sum().reset_index().sort_values('Amount', ascending=True)
        fig_p = px.bar(p_data.tail(10), x='Amount', y='Payer', orientation='h', template="plotly_dark", title="TOP 10 PAYERS")
        st.plotly_chart(fig_p, use_container_width=True)

    # --- ROW 3: Stacked Bar & Pareto ---
    c_bottom_l, c_bottom_r = st.columns([1, 1])

    with c_bottom_l:
        # 4. Stacked Bar Chart: Revenue Composition by Year & Category
        comp_data = filtered_df.groupby(['Year', 'Category'])['Amount'].sum().reset_index()
        # Sort category names in legend/stack correctly
        comp_data['sort_idx'] = comp_data['Category'].map(lambda x: month_order.get(x, 100))
        comp_data = comp_data.sort_values(['Year', 'sort_idx'])
        
        fig_comp = px.bar(comp_data, x='Year', y='Amount', color='Category',
                          template="plotly_dark",
                          barmode='stack',
                          title="REVENUE COMPOSITION BY YEAR",
                          color_discrete_sequence=['#00E5FF', '#2979FF', '#7000FF', '#FF00E5'])
        
        fig_comp.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False, dtick=1),
            yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)')
        )
        st.plotly_chart(fig_comp, use_container_width=True)

    with c_bottom_r:
        # 5. Pareto Chart: Top Payers Contribution
        pareto_data = filtered_df.groupby('Payer')['Amount'].sum().reset_index().sort_values('Amount', ascending=False)
        pareto_data = pareto_data.head(10)
        pareto_data['cumulative_sum'] = pareto_data['Amount'].cumsum()
        pareto_data['cumulative_perc'] = 100 * pareto_data['cumulative_sum'] / pareto_data['Amount'].sum()
        
        import plotly.graph_objects as go
        fig_pareto = go.Figure()
        
        fig_pareto.add_trace(go.Bar(
            x=pareto_data['Payer'], y=pareto_data['Amount'],
            name="Revenue", marker_color='#2979FF', yaxis='y'
        ))
        
        fig_pareto.add_trace(go.Scatter(
            x=pareto_data['Payer'], y=pareto_data['cumulative_perc'],
            name="Cumulative %", line=dict(color='#00E5FF', width=3), yaxis='y2'
        ))
        
        fig_pareto.update_layout(
            title="TOP 10 PAYERS PARETO ANALYSIS",
            template="plotly_dark",
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(title="Revenue", side="left", showgrid=True, gridcolor='rgba(255,255,255,0.05)'),
            yaxis2=dict(title="Cumulative %", side="right", overlaying='y', range=[0, 105], showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_pareto, use_container_width=True)
