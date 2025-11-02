"""
Utility functions for data analysis and visualization
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from sklearn.impute import KNNImputer
from sklearn.preprocessing import LabelEncoder
import json
import chardet


def detect_encoding(filepath):
    """Detect file encoding"""
    with open(filepath, 'rb') as f:
        result = chardet.detect(f.read(100000))
    return result['encoding'] or 'utf-8'


def analyze_dataset(df):
    """
    Perform comprehensive dataset analysis
    Returns summary statistics and metadata
    """
    analysis = {
        'total_rows': int(df.shape[0]),
        'total_columns': int(df.shape[1]),
        'columns': list(df.columns),
        'dtypes': df.dtypes.astype(str).to_dict(),
        'missing_values': int(df.isnull().sum().sum()),
        'missing_values_detail': df.isnull().sum().to_dict(),
        'missing_percentages': (df.isnull().sum() / len(df) * 100).round(2).to_dict(),
        'unique_values': df.nunique().to_dict(),
        'memory_usage': f"{df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
    }
    
    # Descriptive statistics for numerical columns
    numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    analysis['numerical_columns'] = len(numerical_cols)
    if numerical_cols:
        desc_stats = df[numerical_cols].describe().to_dict()
        analysis['descriptive_stats'] = desc_stats
    
    # Categorical column info
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    analysis['categorical_columns'] = len(categorical_cols)
    if categorical_cols:
        cat_info = {}
        for col in categorical_cols:
            value_counts = df[col].value_counts().head(10).to_dict()
            cat_info[col] = {
                'top_values': value_counts,
                'unique_count': int(df[col].nunique())
            }
        analysis['categorical_info'] = cat_info
    
    return analysis


def get_column_info(df):
    """
    Get detailed information about each column
    Returns dictionary with column names as keys
    """
    column_info = {}
    
    for col in df.columns:
        try:
            is_numerical = pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_bool_dtype(df[col])
            is_categorical = pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_categorical_dtype(df[col])
            
            info = {
                'name': col,
                'dtype': str(df[col].dtype),
                'type': 'numerical' if is_numerical else 'categorical',
                'missing': int(df[col].isnull().sum()),
                'missing_count': int(df[col].isnull().sum()),
                'missing_percentage': round(df[col].isnull().sum() / len(df) * 100, 2) if len(df) > 0 else 0,
                'unique': int(df[col].nunique()),
                'unique_values': int(df[col].nunique()),
                'is_numerical': is_numerical,
                'is_categorical': is_categorical
            }
            
            if is_numerical:
                try:
                    info['min'] = float(df[col].min()) if not pd.isna(df[col].min()) else None
                    info['max'] = float(df[col].max()) if not pd.isna(df[col].max()) else None
                    info['mean'] = float(df[col].mean()) if not pd.isna(df[col].mean()) else None
                    info['median'] = float(df[col].median()) if not pd.isna(df[col].median()) else None
                    info['std'] = float(df[col].std()) if not pd.isna(df[col].std()) else None
                    info['q25'] = float(df[col].quantile(0.25)) if not pd.isna(df[col].quantile(0.25)) else None
                    info['q75'] = float(df[col].quantile(0.75)) if not pd.isna(df[col].quantile(0.75)) else None
                    info['count'] = int(df[col].count())
                except Exception as e:
                    print(f"Error calculating stats for {col}: {e}")
            
            column_info[col] = info
        except Exception as e:
            print(f"Error processing column {col}: {e}")
            continue
    
    return column_info


def get_visualization_recommendations(df):
    """
    Recommend appropriate visualizations based on data types
    Task requirements:
    - Histogram → View numeric column distribution (numerical only)
    - Bar Chart → Frequency of categorical variables (categorical only)
    - Box Plot → Detect outliers (numerical only)
    - Heatmap → View correlation between numeric columns (numerical only)
    - Scatter Plot → Relationship between two variables (numerical only)
    - Pairplot → Multi-variable relationships (not implemented yet)
    """
    recommendations = []
    
    numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    
    # Distribution visualizations for NUMERICAL data only
    if numerical_cols:
        recommendations.append({
            'category': 'Distribution (Numerical)',
            'plots': [
                {'type': 'histogram', 'name': 'Histogram', 'dimensions': 1, 'suitable_for': 'numerical', 'description': 'View numeric column distribution'},
                {'type': 'box', 'name': 'Box Plot', 'dimensions': 1, 'suitable_for': 'numerical', 'description': 'Detect outliers'},
            ]
        })
    
    # Frequency visualizations for CATEGORICAL data only
    if categorical_cols:
        recommendations.append({
            'category': 'Frequency (Categorical)',
            'plots': [
                {'type': 'bar', 'name': 'Bar Chart', 'dimensions': 1, 'suitable_for': 'categorical', 'description': 'Frequency of categorical variables'},
                {'type': 'pie', 'name': 'Pie Chart', 'dimensions': 1, 'suitable_for': 'categorical', 'description': 'Proportion of categories'},
            ]
        })
    
    # Relationship visualizations for NUMERICAL data (2D)
    if len(numerical_cols) >= 2:
        recommendations.append({
            'category': 'Relationships (Numerical)',
            'plots': [
                {'type': 'scatter', 'name': 'Scatter Plot', 'dimensions': 2, 'suitable_for': 'numerical', 'description': 'Relationship between two variables'},
                {'type': 'line', 'name': 'Line Plot', 'dimensions': 2, 'suitable_for': 'numerical', 'description': 'Trend over sequence'},
                {'type': 'heatmap_corr', 'name': 'Correlation Heatmap', 'dimensions': 'multi', 'suitable_for': 'numerical', 'description': 'View correlation between numeric columns'},
            ]
        })
    
    # 3D visualizations for NUMERICAL data only
    if len(numerical_cols) >= 3:
        recommendations.append({
            'category': '3D Visualizations (Numerical)',
            'plots': [
                {'type': 'scatter3d', 'name': '3D Scatter Plot', 'dimensions': 3, 'suitable_for': 'numerical', 'description': '3D relationship'},
                {'type': 'surface3d', 'name': '3D Surface Plot', 'dimensions': 3, 'suitable_for': 'numerical', 'description': '3D surface'},
                {'type': 'mesh3d', 'name': '3D Mesh Plot', 'dimensions': 3, 'suitable_for': 'numerical', 'description': '3D mesh'},
                {'type': 'scatter3d_animated', 'name': '3D Animated Scatter', 'dimensions': 3, 'suitable_for': 'numerical', 'description': 'Animated 3D visualization'},
            ]
        })
    
    # Multi-variable relationships
    if len(numerical_cols) >= 2:
        recommendations.append({
            'category': 'Multi-variable Analysis',
            'plots': [
                {'type': 'pairplot', 'name': 'Pairplot Matrix', 'dimensions': 'multi', 'suitable_for': 'numerical', 'description': 'Pairwise relationships between all numerical variables'},
            ]
        })
    
    # Mixed type visualizations
    if numerical_cols and categorical_cols:
        recommendations.append({
            'category': 'Mixed Analysis',
            'plots': [
                {'type': 'grouped_bar', 'name': 'Grouped Bar Chart', 'dimensions': 2, 'suitable_for': 'mixed', 'description': 'Compare categories'},
                {'type': 'box_grouped', 'name': 'Grouped Box Plot', 'dimensions': 2, 'suitable_for': 'mixed', 'description': 'Distribution by category'},
            ]
        })
    
    return recommendations


def generate_visualization(df, viz_type, x_column=None, y_column=None, z_column=None):
    """
    Generate Plotly visualization based on type and columns
    """
    fig = None
    
    try:
        if viz_type == 'histogram':
            fig = px.histogram(df, x=x_column, title=f'Histogram of {x_column}',
                             color_discrete_sequence=['#2563eb'])
            
        elif viz_type == 'box':
            fig = px.box(df, y=x_column, title=f'Box Plot of {x_column}',
                        color_discrete_sequence=['#2563eb'])
            
        elif viz_type == 'violin':
            fig = px.violin(df, y=x_column, title=f'Violin Plot of {x_column}',
                           color_discrete_sequence=['#2563eb'])
            
        elif viz_type == 'bar':
            value_counts = df[x_column].value_counts().head(20)
            fig = px.bar(x=value_counts.index, y=value_counts.values,
                        title=f'Bar Chart of {x_column}',
                        labels={'x': x_column, 'y': 'Count'},
                        color_discrete_sequence=['#2563eb'])
            
        elif viz_type == 'pie':
            value_counts = df[x_column].value_counts().head(10)
            fig = px.pie(values=value_counts.values, names=value_counts.index,
                        title=f'Pie Chart of {x_column}',
                        color_discrete_sequence=px.colors.sequential.Blues)
            
        elif viz_type == 'scatter':
            fig = px.scatter(df, x=x_column, y=y_column,
                           title=f'Scatter Plot: {x_column} vs {y_column}',
                           color_discrete_sequence=['#2563eb'])
            
        elif viz_type == 'line':
            fig = px.line(df, x=x_column, y=y_column,
                         title=f'Line Plot: {x_column} vs {y_column}',
                         color_discrete_sequence=['#2563eb'])
            
        elif viz_type == 'scatter3d':
            fig = px.scatter_3d(df, x=x_column, y=y_column, z=z_column,
                              title=f'3D Scatter: {x_column}, {y_column}, {z_column}',
                              color_discrete_sequence=['#2563eb'])
            fig.update_traces(marker=dict(size=5, opacity=0.8))
            fig.update_layout(scene=dict(
                xaxis_title=x_column,
                yaxis_title=y_column,
                zaxis_title=z_column
            ), height=700)
            
        elif viz_type == 'surface3d':
            # Create grid for surface plot
            df_clean = df[[x_column, y_column, z_column]].dropna()
            fig = go.Figure(data=[go.Surface(
                x=df_clean[x_column],
                y=df_clean[y_column],
                z=df_clean[z_column],
                colorscale='Viridis'
            )])
            fig.update_layout(
                title=f'3D Surface: {x_column}, {y_column}, {z_column}',
                scene=dict(xaxis_title=x_column, yaxis_title=y_column, zaxis_title=z_column)
            )
            
        elif viz_type == 'mesh3d':
            df_clean = df[[x_column, y_column, z_column]].dropna()
            fig = go.Figure(data=[go.Mesh3d(
                x=df_clean[x_column],
                y=df_clean[y_column],
                z=df_clean[z_column],
                opacity=0.7,
                color='cyan'
            )])
            fig.update_layout(
                title=f'3D Mesh: {x_column}, {y_column}, {z_column}',
                scene=dict(xaxis_title=x_column, yaxis_title=y_column, zaxis_title=z_column)
            )
            
        elif viz_type == 'heatmap_corr':
            numerical_cols = df.select_dtypes(include=[np.number]).columns
            if len(numerical_cols) < 2:
                return None
            corr_matrix = df[numerical_cols].corr()
            fig = px.imshow(corr_matrix,
                          title='Correlation Heatmap',
                          color_continuous_scale='RdBu_r',
                          aspect='auto',
                          labels=dict(color="Correlation"))
            
        elif viz_type == 'grouped_bar':
            fig = px.histogram(df, x=x_column, color=y_column,
                             title=f'Grouped Bar: {x_column} by {y_column}',
                             barmode='group')
            
        elif viz_type == 'box_grouped':
            fig = px.box(df, x=x_column, y=y_column,
                        title=f'Grouped Box Plot: {y_column} by {x_column}')
        
        elif viz_type == 'scatter3d_animated':
            # Enhanced 3D scatter with markers and colors
            df_clean = df[[x_column, y_column, z_column]].dropna()
            fig = go.Figure(data=[go.Scatter3d(
                x=df_clean[x_column],
                y=df_clean[y_column],
                z=df_clean[z_column],
                mode='markers',
                marker=dict(
                    size=8,
                    color=df_clean[z_column],
                    colorscale='Viridis',
                    showscale=True,
                    opacity=0.8,
                    line=dict(color='white', width=0.5)
                ),
                text=[f'{x_column}: {x}<br>{y_column}: {y}<br>{z_column}: {z}' 
                      for x, y, z in zip(df_clean[x_column], df_clean[y_column], df_clean[z_column])],
                hoverinfo='text'
            )])
            fig.update_layout(
                title=f'3D Animated Scatter: {x_column}, {y_column}, {z_column}',
                scene=dict(
                    xaxis_title=x_column,
                    yaxis_title=y_column,
                    zaxis_title=z_column,
                    camera=dict(
                        eye=dict(x=1.5, y=1.5, z=1.5)
                    )
                ),
                height=700
            )
        
        elif viz_type == 'pairplot':
            # Create pairplot matrix for numerical columns
            numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            # Limit to first 5 numerical columns to avoid overcrowding
            cols_to_plot = numerical_cols[:5] if len(numerical_cols) > 5 else numerical_cols
            
            from plotly.subplots import make_subplots
            
            n = len(cols_to_plot)
            fig = make_subplots(
                rows=n, cols=n,
                subplot_titles=[f'{c1} vs {c2}' if i != j else c1 
                               for i, c1 in enumerate(cols_to_plot) 
                               for j, c2 in enumerate(cols_to_plot)],
                vertical_spacing=0.05,
                horizontal_spacing=0.05
            )
            
            for i, col1 in enumerate(cols_to_plot):
                for j, col2 in enumerate(cols_to_plot):
                    if i == j:
                        # Diagonal: histogram
                        fig.add_trace(
                            go.Histogram(x=df[col1], name=col1, showlegend=False,
                                       marker_color='#2563eb'),
                            row=i+1, col=j+1
                        )
                    else:
                        # Off-diagonal: scatter
                        fig.add_trace(
                            go.Scatter(x=df[col2], y=df[col1], mode='markers',
                                     name=f'{col1} vs {col2}', showlegend=False,
                                     marker=dict(size=4, color='#2563eb', opacity=0.6)),
                            row=i+1, col=j+1
                        )
            
            fig.update_layout(
                title=f'Pairplot Matrix - {len(cols_to_plot)} Variables',
                height=200*n,
                showlegend=False
            )
        
        if fig:
            # Apply consistent modern theme
            fig.update_layout(
                template='plotly_white',
                paper_bgcolor='white',
                plot_bgcolor='#f8fafc',
                font=dict(color='#1e293b', size=12, family='Inter, sans-serif'),
                title_font_size=18,
                title_font_color='#0f172a',
                hoverlabel=dict(bgcolor='white', font_size=12, font_family='Inter')
            )
            
            return json.loads(fig.to_json())
        
        return None
    
    except Exception as e:
        raise Exception(f"Visualization error: {str(e)}")


def perform_imputation(df, strategy, columns=None):
    """
    Perform missing value imputation
    Strategies: drop, mean, median, mode, knn, forward, backward
    """
    df_imputed = df.copy()
    report = {}
    
    # Determine columns to impute
    if columns is None:
        columns = df.columns[df.isnull().any()].tolist()
    
    if not columns:
        return df_imputed, {'message': 'No missing values found'}
    
    try:
        if strategy == 'drop':
            before_count = len(df_imputed)
            df_imputed = df_imputed.dropna(subset=columns)
            after_count = len(df_imputed)
            report = {
                'strategy': 'Drop rows',
                'rows_removed': before_count - after_count,
                'columns_affected': columns
            }
        
        elif strategy == 'mean':
            for col in columns:
                if pd.api.types.is_numeric_dtype(df_imputed[col]):
                    mean_val = df_imputed[col].mean()
                    count = df_imputed[col].isnull().sum()
                    df_imputed[col].fillna(mean_val, inplace=True)
                    report[col] = {'filled_with': 'mean', 'value': mean_val, 'count': int(count)}
        
        elif strategy == 'median':
            for col in columns:
                if pd.api.types.is_numeric_dtype(df_imputed[col]):
                    median_val = df_imputed[col].median()
                    count = df_imputed[col].isnull().sum()
                    df_imputed[col].fillna(median_val, inplace=True)
                    report[col] = {'filled_with': 'median', 'value': median_val, 'count': int(count)}
        
        elif strategy == 'mode':
            for col in columns:
                if not df_imputed[col].mode().empty:
                    mode_val = df_imputed[col].mode()[0]
                    count = df_imputed[col].isnull().sum()
                    df_imputed[col].fillna(mode_val, inplace=True)
                    report[col] = {'filled_with': 'mode', 'value': str(mode_val), 'count': int(count)}
        
        elif strategy == 'forward':
            for col in columns:
                count = df_imputed[col].isnull().sum()
                df_imputed[col].fillna(method='ffill', inplace=True)
                report[col] = {'filled_with': 'forward_fill', 'count': int(count)}
        
        elif strategy == 'backward':
            for col in columns:
                count = df_imputed[col].isnull().sum()
                df_imputed[col].fillna(method='bfill', inplace=True)
                report[col] = {'filled_with': 'backward_fill', 'count': int(count)}
        
        elif strategy == 'knn':
            # KNN imputation for numerical columns
            numerical_cols = [col for col in columns if pd.api.types.is_numeric_dtype(df_imputed[col])]
            
            if numerical_cols:
                imputer = KNNImputer(n_neighbors=5)
                df_imputed[numerical_cols] = imputer.fit_transform(df_imputed[numerical_cols])
                
                for col in numerical_cols:
                    report[col] = {'filled_with': 'KNN', 'neighbors': 5}
            
            # For categorical, use mode
            categorical_cols = [col for col in columns if col not in numerical_cols]
            for col in categorical_cols:
                if not df_imputed[col].mode().empty:
                    mode_val = df_imputed[col].mode()[0]
                    count = df_imputed[col].isnull().sum()
                    df_imputed[col].fillna(mode_val, inplace=True)
                    report[col] = {'filled_with': 'mode (categorical)', 'value': str(mode_val), 'count': int(count)}
        
        return df_imputed, report
    
    except Exception as e:
        raise Exception(f"Imputation error: {str(e)}")


def get_encoding_recommendations(df):
    """
    Analyze categorical columns and recommend encoding strategy
    Returns recommendations with reasoning
    """
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    
    if not categorical_cols:
        return {'message': 'No categorical columns found'}
    
    recommendations = {}
    
    for col in categorical_cols:
        unique_count = df[col].nunique()
        total_count = len(df)
        cardinality_ratio = unique_count / total_count
        
        # Determine best encoding technique
        if unique_count == 2:
            recommended = 'label_encoding'
            reason = 'Binary categorical variable (2 unique values) - Label Encoding is efficient'
        elif unique_count <= 10:
            recommended = 'one_hot_encoding'
            reason = f'Low cardinality ({unique_count} unique values) - One-Hot Encoding won\'t create too many features'
        elif unique_count <= 50:
            recommended = 'target_encoding'
            reason = f'Medium cardinality ({unique_count} unique values) - Target Encoding or Frequency Encoding recommended'
        else:
            recommended = 'frequency_encoding'
            reason = f'High cardinality ({unique_count} unique values) - Frequency Encoding to avoid dimensionality explosion'
        
        recommendations[col] = {
            'unique_count': int(unique_count),
            'cardinality_ratio': float(cardinality_ratio),
            'recommended_technique': recommended,
            'reason': reason,
            'sample_values': df[col].value_counts().head(5).to_dict()
        }
    
    return recommendations


def perform_encoding(df, encoding_config):
    """
    Perform categorical encoding based on configuration
    
    encoding_config: {
        'column_name': {
            'technique': 'one_hot_encoding' | 'label_encoding' | 'frequency_encoding' | 'target_encoding',
            'target_col': 'column_name' (only for target_encoding)
        }
    }
    """
    df_encoded = df.copy()
    encoding_report = {}
    
    try:
        for col, config in encoding_config.items():
            if col not in df.columns:
                continue
            
            technique = config.get('technique')
            original_type = str(df[col].dtype)
            
            if technique == 'one_hot_encoding':
                # One-Hot Encoding
                dummies = pd.get_dummies(df[col], prefix=col, drop_first=False)
                df_encoded = pd.concat([df_encoded, dummies], axis=1)
                df_encoded = df_encoded.drop(columns=[col])
                
                encoding_report[col] = {
                    'technique': 'One-Hot Encoding',
                    'original_type': original_type,
                    'new_columns': list(dummies.columns),
                    'num_new_columns': len(dummies.columns)
                }
            
            elif technique == 'label_encoding':
                # Label Encoding
                le = LabelEncoder()
                df_encoded[col] = le.fit_transform(df[col].astype(str)).astype('int64')
                
                encoding_report[col] = {
                    'technique': 'Label Encoding',
                    'original_type': original_type,
                    'new_type': 'int64',
                    'mapping': dict(enumerate(le.classes_)),
                    'num_unique': len(le.classes_)
                }
            
            elif technique == 'frequency_encoding':
                # Frequency Encoding
                freq_map = df[col].value_counts(normalize=True).to_dict()
                df_encoded[col] = df[col].map(freq_map).astype('float64')
                
                encoding_report[col] = {
                    'technique': 'Frequency Encoding',
                    'original_type': original_type,
                    'new_type': 'float64',
                    'description': 'Values replaced with their frequency in the dataset'
                }
            
            elif technique == 'target_encoding':
                # Target Encoding (requires target column)
                target_col = config.get('target_col')
                if target_col and target_col in df.columns:
                    # Calculate mean of target for each category
                    target_means = df.groupby(col)[target_col].mean().to_dict()
                    df_encoded[col] = df[col].map(target_means).astype('float64')
                    
                    encoding_report[col] = {
                        'technique': 'Target Encoding',
                        'original_type': original_type,
                        'new_type': 'float64',
                        'target_column': target_col,
                        'description': f'Values replaced with mean of {target_col} for each category'
                    }
                else:
                    encoding_report[col] = {
                        'technique': 'Target Encoding',
                        'status': 'Failed',
                        'error': 'Target column not specified or not found'
                    }
        
        return df_encoded, encoding_report
    
    except Exception as e:
        raise Exception(f"Encoding error: {str(e)}")
