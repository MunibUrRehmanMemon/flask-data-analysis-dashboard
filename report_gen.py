"""
PDF Report Generation Module
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from datetime import datetime
import plotly.graph_objects as go
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import json
import os
from io import BytesIO
import tempfile


def create_matplotlib_image(viz_data, df):
    """
    Create a matplotlib/seaborn visualization and return as BytesIO object
    """
    try:
        viz_type = viz_data['type']
        columns = viz_data.get('columns', {})
        x_col = columns.get('x')
        y_col = columns.get('y')
        z_col = columns.get('z')
        
        # Create figure
        fig, ax = plt.subplots(figsize=(10, 6))
        plt.style.use('seaborn-v0_8-darkgrid')
        
        if viz_type == 'histogram':
            if x_col and x_col in df.columns:
                df[x_col].hist(bins=30, ax=ax, color='#2563eb', edgecolor='black', alpha=0.7)
                ax.set_xlabel(x_col, fontsize=12)
                ax.set_ylabel('Frequency', fontsize=12)
                ax.set_title(f'Histogram of {x_col}', fontsize=14, fontweight='bold')
        
        elif viz_type == 'bar_chart':
            if x_col and y_col and x_col in df.columns and y_col in df.columns:
                value_counts = df[x_col].value_counts().head(20)
                value_counts.plot(kind='bar', ax=ax, color='#2563eb', edgecolor='black')
                ax.set_xlabel(x_col, fontsize=12)
                ax.set_ylabel('Count', fontsize=12)
                ax.set_title(f'Bar Chart: {x_col}', fontsize=14, fontweight='bold')
                plt.xticks(rotation=45, ha='right')
        
        elif viz_type == 'scatter_plot':
            if x_col and y_col and x_col in df.columns and y_col in df.columns:
                ax.scatter(df[x_col], df[y_col], alpha=0.6, color='#2563eb', edgecolors='black', linewidth=0.5)
                ax.set_xlabel(x_col, fontsize=12)
                ax.set_ylabel(y_col, fontsize=12)
                ax.set_title(f'Scatter Plot: {x_col} vs {y_col}', fontsize=14, fontweight='bold')
                ax.grid(True, alpha=0.3)
        
        elif viz_type == 'line_chart':
            if x_col and y_col and x_col in df.columns and y_col in df.columns:
                df_sorted = df.sort_values(x_col)
                ax.plot(df_sorted[x_col], df_sorted[y_col], color='#2563eb', linewidth=2, marker='o', markersize=4)
                ax.set_xlabel(x_col, fontsize=12)
                ax.set_ylabel(y_col, fontsize=12)
                ax.set_title(f'Line Chart: {x_col} vs {y_col}', fontsize=14, fontweight='bold')
                ax.grid(True, alpha=0.3)
        
        elif viz_type == 'box_plot':
            if x_col and x_col in df.columns:
                df.boxplot(column=x_col, ax=ax)
                ax.set_ylabel(x_col, fontsize=12)
                ax.set_title(f'Box Plot: {x_col}', fontsize=14, fontweight='bold')
                ax.grid(True, alpha=0.3)
        
        elif viz_type == 'correlation_heatmap':
            numerical_cols = df.select_dtypes(include=['number']).columns
            if len(numerical_cols) >= 2:
                corr_matrix = df[numerical_cols].corr()
                sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='coolwarm', 
                           center=0, square=True, ax=ax, cbar_kws={'shrink': 0.8})
                ax.set_title('Correlation Heatmap', fontsize=14, fontweight='bold')
                plt.tight_layout()
        
        elif viz_type == 'pie_chart':
            if x_col and x_col in df.columns:
                value_counts = df[x_col].value_counts().head(10)
                colors_list = plt.cm.Set3(range(len(value_counts)))
                ax.pie(value_counts, labels=value_counts.index, autopct='%1.1f%%', 
                      colors=colors_list, startangle=90)
                ax.set_title(f'Pie Chart: {x_col}', fontsize=14, fontweight='bold')
        
        elif viz_type == '3d_scatter':
            if x_col and y_col and z_col and all(c in df.columns for c in [x_col, y_col, z_col]):
                from mpl_toolkits.mplot3d import Axes3D
                fig = plt.figure(figsize=(10, 8))
                ax = fig.add_subplot(111, projection='3d')
                ax.scatter(df[x_col], df[y_col], df[z_col], c='#2563eb', alpha=0.6, edgecolors='black', linewidth=0.5)
                ax.set_xlabel(x_col, fontsize=10)
                ax.set_ylabel(y_col, fontsize=10)
                ax.set_zlabel(z_col, fontsize=10)
                ax.set_title(f'3D Scatter: {x_col}, {y_col}, {z_col}', fontsize=12, fontweight='bold')
        
        plt.tight_layout()
        
        # Save to BytesIO
        img_buffer = BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close(fig)
        
        return img_buffer
        
    except Exception as e:
        print(f"Error creating matplotlib image: {e}")
        plt.close('all')
        return None


def generate_pdf_report(session_data, output_path):
    """
    Generate comprehensive PDF report with all analysis results
    """
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#2563eb'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#2563eb'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )
    
    subheading_style = ParagraphStyle(
        'CustomSubHeading',
        parent=styles['Heading3'],
        fontSize=14,
        textColor=colors.HexColor('#1d4ed8'),
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.black,
        alignment=TA_JUSTIFY
    )
    
    # Title
    elements.append(Paragraph("Data exploration", title_style))
    elements.append(Spacer(1, 12))
    
    # Metadata
    metadata_text = f"""
    <b>Dataset:</b> {session_data['filename']}<br/>
    <b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
    """
    elements.append(Paragraph(metadata_text, normal_style))
    elements.append(Spacer(1, 20))
    
    # Dataset Overview
    elements.append(Paragraph("1. Dataset Overview", heading_style))
    
    analysis = session_data['analysis']
    
    overview_text = f"""
    This report provides a comprehensive analysis of the uploaded dataset. 
    The dataset contains <b>{analysis['total_rows']:,} rows</b> and <b>{analysis['total_columns']} columns</b>.
    Total memory usage: <b>{analysis['memory_usage']}</b>.
    """
    elements.append(Paragraph(overview_text, normal_style))
    elements.append(Spacer(1, 12))
    
    # Missing Values Summary
    missing_count = analysis.get('missing_values', 0)
    if missing_count > 0:
        elements.append(Paragraph("1.1 Missing Values", subheading_style))
        missing_text = f"""
        The dataset contains <b>{missing_count:,} missing values</b> across various columns.
        """
        elements.append(Paragraph(missing_text, normal_style))
        
        # Create missing values table
        missing_data = []
        missing_data.append(['Column', 'Missing Count', 'Percentage'])
        
        for col, count in analysis['missing_values'].items():
            if count > 0:
                percentage = analysis['missing_percentages'][col]
                missing_data.append([col, str(count), f"{percentage}%"])
        
        if len(missing_data) > 1:
            missing_table = Table(missing_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
            missing_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(Spacer(1, 12))
            elements.append(missing_table)
        
        # Imputation info if applied
        if 'imputation_applied' in session_data:
            elements.append(Spacer(1, 12))
            imp_info = session_data['imputation_applied']
            imp_text = f"""
            <b>Imputation Strategy Applied:</b> {imp_info['strategy']}<br/>
            Missing values have been handled using the {imp_info['strategy']} method.
            """
            elements.append(Paragraph(imp_text, normal_style))
    
    elements.append(Spacer(1, 20))
    
    # Column Information
    elements.append(Paragraph("2. Column Information", heading_style))
    
    col_data = []
    col_data.append(['Column Name', 'Data Type', 'Unique Values'])
    
    for col in analysis['columns']:
        dtype = str(analysis['dtypes'][col])
        unique = str(analysis['unique_values'][col])
        col_data.append([col, dtype, unique])
    
    col_table = Table(col_data, colWidths=[2.5*inch, 2*inch, 1.5*inch])
    col_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 8)
    ]))
    elements.append(Spacer(1, 12))
    elements.append(col_table)
    elements.append(Spacer(1, 20))
    
    # Descriptive Statistics
    if 'descriptive_stats' in analysis:
        elements.append(PageBreak())
        elements.append(Paragraph("3. Descriptive Statistics", heading_style))
        elements.append(Spacer(1, 12))
        
        desc_stats = analysis['descriptive_stats']
        
        # Create statistics table for each numerical column
        for col_name, stats in desc_stats.items():
            elements.append(Paragraph(f"3.{list(desc_stats.keys()).index(col_name) + 1} {col_name}", subheading_style))
            
            stats_data = []
            stats_data.append(['Statistic', 'Value'])
            
            for stat_name, value in stats.items():
                if isinstance(value, (int, float)):
                    stats_data.append([stat_name.capitalize(), f"{value:.4f}"])
            
            stats_table = Table(stats_data, colWidths=[2*inch, 2*inch])
            stats_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1d4ed8')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(Spacer(1, 8))
            elements.append(stats_table)
            elements.append(Spacer(1, 12))
    
    # Categorical Data Summary
    if 'categorical_info' in analysis:
        elements.append(PageBreak())
        elements.append(Paragraph("4. Categorical Data Summary", heading_style))
        elements.append(Spacer(1, 12))
        
        cat_info = analysis['categorical_info']
        
        for idx, (col_name, info) in enumerate(cat_info.items(), 1):
            elements.append(Paragraph(f"4.{idx} {col_name}", subheading_style))
            
            cat_text = f"<b>Unique Values:</b> {info['unique_count']}<br/><b>Top Values:</b>"
            elements.append(Paragraph(cat_text, normal_style))
            
            # Top values table
            top_data = []
            top_data.append(['Value', 'Count'])
            
            for value, count in list(info['top_values'].items())[:10]:
                top_data.append([str(value)[:50], str(count)])
            
            top_table = Table(top_data, colWidths=[3*inch, 1.5*inch])
            top_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1d4ed8')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 9)
            ]))
            elements.append(Spacer(1, 8))
            elements.append(top_table)
            elements.append(Spacer(1, 16))
    
    # Visualizations Section
    if 'visualizations' in session_data and session_data['visualizations']:
        elements.append(PageBreak())
        elements.append(Paragraph("5. Data Visualizations", heading_style))
        elements.append(Spacer(1, 12))
        
        viz_text = """
        The following visualizations were generated during the analysis session to explore 
        patterns, distributions, and relationships within the data.
        """
        elements.append(Paragraph(viz_text, normal_style))
        elements.append(Spacer(1, 20))
        
        # Get the dataframe for matplotlib visualization
        df = session_data.get('dataframe')
        
        for idx, viz in enumerate(session_data['visualizations'], 1):
            try:
                # Create matplotlib image instead of plotly
                img_buffer = create_matplotlib_image(viz, df)
                
                if img_buffer:
                    # Add to PDF
                    img = Image(img_buffer, width=6*inch, height=4*inch)
                    
                    columns = viz.get('columns', {})
                    viz_caption = f"Figure {idx}: {viz['type'].replace('_', ' ').title()}"
                    if columns.get('x'):
                        viz_caption += f" - {columns['x']}"
                    if columns.get('y'):
                        viz_caption += f" vs {columns['y']}"
                    if columns.get('z'):
                        viz_caption += f" vs {columns['z']}"
                    
                    elements.append(Paragraph(viz_caption, subheading_style))
                    elements.append(Spacer(1, 8))
                elements.append(img)
                elements.append(Spacer(1, 20))
                
                if idx % 2 == 0:  # Page break after every 2 visualizations
                    elements.append(PageBreak())
            
            except Exception as e:
                error_text = f"<i>Error rendering visualization {idx}: {str(e)}</i>"
                elements.append(Paragraph(error_text, normal_style))
                elements.append(Spacer(1, 12))
    
    # Conclusion
    elements.append(PageBreak())
    elements.append(Paragraph("6. Conclusion", heading_style))
    
    conclusion_text = """
    This automated report has provided a comprehensive analysis of the uploaded dataset, including:
    <br/><br/>
    • Dataset overview with shape and structure information<br/>
    • Missing value analysis and imputation strategies<br/>
    • Detailed column information and data types<br/>
    • Descriptive statistics for numerical variables<br/>
    • Categorical data distribution summaries<br/>
    • Interactive visualizations exported as static images<br/>
    <br/>
    This dashboard provides an intelligent, automated approach to exploratory data analysis (EDA) 
    with support for various visualization types, missing data handling strategies, and 
    comprehensive reporting capabilities.
    <br/><br/>
    <i>Generated on: {}</i>
    """.format(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    elements.append(Paragraph(conclusion_text, normal_style))
    
    # Build PDF
    doc.build(elements)
    
    return output_path
