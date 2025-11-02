from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import os
import pandas as pd
import numpy as np
import json
from werkzeug.utils import secure_filename
import uuid
from io import BytesIO
import pickle
import google.generativeai as genai
from utils import (
    analyze_dataset,
    get_column_info,
    generate_visualization,
    perform_imputation,
    detect_encoding,
    get_visualization_recommendations,
    get_encoding_recommendations,
    perform_encoding
)
from report_gen import generate_pdf_report

app = Flask(__name__)
CORS(app)

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SESSION_FOLDER'] = 'sessions'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024
app.config['ALLOWED_EXTENSIONS'] = {'csv'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['SESSION_FOLDER'], exist_ok=True)

# Helper functions for session management
def save_session(file_id, data):
    """Save session data to disk"""
    session_file = os.path.join(app.config['SESSION_FOLDER'], f'{file_id}.pkl')
    with open(session_file, 'wb') as f:
        pickle.dump(data, f)

def load_session(file_id):
    """Load session data from disk"""
    session_file = os.path.join(app.config['SESSION_FOLDER'], f'{file_id}.pkl')
    if os.path.exists(session_file):
        with open(session_file, 'rb') as f:
            return pickle.load(f)
    return None

def session_exists(file_id):
    """Check if session exists"""
    session_file = os.path.join(app.config['SESSION_FOLDER'], f'{file_id}.pkl')
    return os.path.exists(session_file)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        file_id = str(uuid.uuid4())[:8]
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}_{filename}")
        
        file.save(filepath)
        
        encoding = detect_encoding(filepath)
        
        try:
            df = pd.read_csv(filepath, encoding=encoding)
        except:
            for sep in [',', ';', '\t', '|']:
                try:
                    df = pd.read_csv(filepath, encoding=encoding, sep=sep)
                    break
                except:
                    continue
            else:
                return jsonify({'error': 'Failed to parse CSV'}), 400
        
        analysis = analyze_dataset(df)
        
        save_session(file_id, {
            'filepath': filepath,
            'filename': filename,
            'dataframe': df,
            'analysis': analysis,
            'encoding': encoding
        })
        
        return jsonify({
            'file_id': file_id,
            'filename': filename,
            'analysis': analysis
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/columns/<file_id>', methods=['GET'])
def get_columns(file_id):
    try:
        print(f"Getting columns for file_id: {file_id}", flush=True)
        if not session_exists(file_id):
            print(f"Session not found for file_id: {file_id}", flush=True)
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        df = session_data['dataframe']
        print(f"Dataframe shape: {df.shape}", flush=True)
        print(f"Dataframe columns: {list(df.columns)}", flush=True)
        
        column_info = get_column_info(df)
        print(f"Column info generated: {len(column_info)} columns", flush=True)
        
        return jsonify(column_info)
    
    except Exception as e:
        print(f"Error in get_columns: {str(e)}", flush=True)
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/visualize', methods=['POST'])
def visualize():
    try:
        data = request.json
        file_id = data.get('file_id')
        viz_type = data.get('viz_type')
        x_column = data.get('x_column')
        y_column = data.get('y_column')
        z_column = data.get('z_column')
        
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        df = session_data['dataframe']
        
        fig_data = generate_visualization(df, viz_type, x_column, y_column, z_column)
        
        if fig_data is None:
            return jsonify({'error': 'Failed to generate visualization'}), 400
        
        if 'visualizations' not in session_data:
            session_data['visualizations'] = []
        
        session_data['visualizations'].append({
            'type': viz_type,
            'fig_json': fig_data,
            'columns': {'x': x_column, 'y': y_column, 'z': z_column}
        })
        
        save_session(file_id, session_data)
        
        return jsonify({
            'figure': fig_data,
            'viz_type': viz_type
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/impute', methods=['POST'])
def impute():
    try:
        data = request.json
        file_id = data.get('file_id')
        strategy = data.get('strategy')
        columns = data.get('columns')
        
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        df = session_data['dataframe']
        
        imputed_df, report = perform_imputation(df, strategy, columns)
        
        session_data['dataframe'] = imputed_df
        session_data['analysis'] = analyze_dataset(imputed_df)
        
        save_session(file_id, session_data)
        
        return jsonify({
            'success': True,
            'report': report,
            'analysis': session_data['analysis']
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/report/<file_id>', methods=['GET'])
def download_report(file_id):
    try:
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        
        # Create temporary file for PDF
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], f'report_{file_id}.pdf')
        
        # Generate PDF report
        generate_pdf_report(session_data, pdf_path)
        
        if os.path.exists(pdf_path):
            return send_file(
                pdf_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f"analysis_report_{file_id}.pdf"
            )
        else:
            return jsonify({'error': 'Failed to generate report'}), 500
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/summary/<file_id>', methods=['GET'])
def download_summary(file_id):
    try:
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404

        session_data = load_session(file_id)
        df = session_data.get('dataframe')
        if df is None:
            return jsonify({'error': 'Dataframe not found'}), 404

        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        stats_dict = {}
        
        if numerical_cols:
            num_desc = df[numerical_cols].describe()
            for col in numerical_cols:
                stats_dict[col] = num_desc[col].to_dict()
        
        if categorical_cols:
            for col in categorical_cols:
                stats_dict[col] = {
                    'count': int(df[col].count()),
                    'unique': int(df[col].nunique()),
                    'mean': np.nan,
                    'std': np.nan,
                    'min': np.nan,
                    '25%': np.nan,
                    '50%': np.nan,
                    '75%': np.nan,
                    'max': np.nan
                }
        
        df_stats = pd.DataFrame(stats_dict)
        csv_bytes = df_stats.to_csv(index=True).encode('utf-8')

        return send_file(
            BytesIO(csv_bytes),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f"summary_{file_id}.csv"
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/encoding/recommendations/<file_id>', methods=['GET'])
def get_encoding_recs(file_id):
    """Get encoding recommendations for categorical columns"""
    try:
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        df = session_data['dataframe']
        recommendations = get_encoding_recommendations(df)
        
        return jsonify(recommendations)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/encoding/apply', methods=['POST'])
def apply_encoding():
    """Apply categorical encoding to dataframe"""
    try:
        data = request.json
        file_id = data.get('file_id')
        encoding_config = data.get('encoding_config')
        
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        df = session_data['dataframe']
        
        # Perform encoding
        encoded_df, encoding_report = perform_encoding(df, encoding_config)
        
        # Update session with encoded dataframe
        session_data['dataframe'] = encoded_df
        session_data['analysis'] = analyze_dataset(encoded_df)
        session_data['encoding_applied'] = True
        
        save_session(file_id, session_data)
        
        return jsonify({
            'success': True,
            'report': encoding_report,
            'analysis': session_data['analysis']
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/preview/<file_id>', methods=['GET'])
def get_data_preview(file_id):
    """Get data preview with specified number of rows"""
    try:
        if not session_exists(file_id):
            return jsonify({'error': 'Session not found'}), 404
        
        session_data = load_session(file_id)
        df = session_data['dataframe']
        rows = request.args.get('rows', 20, type=int)
        
        # Get first n rows and replace NaN with None for JSON serialization
        preview_df = df.head(rows).fillna('NULL')
        
        # Convert to dict with proper handling of data types
        preview_data = {
            'columns': list(df.columns),
            'rows': preview_df.values.tolist(),
            'total_rows': len(df),
            'total_columns': len(df.columns)
        }
        
        return jsonify(preview_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/cleanup/<file_id>', methods=['DELETE'])
def cleanup_session(file_id):
    try:
        if session_exists(file_id):
            session_data = load_session(file_id)
            filepath = session_data.get('filepath')
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
            
            # Remove session file
            session_file = os.path.join(app.config['SESSION_FOLDER'], f'{file_id}.pkl')
            if os.path.exists(session_file):
                os.remove(session_file)
            
            return jsonify({'success': True})
        
        return jsonify({'error': 'Session not found'}), 404
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/chatbot', methods=['POST'])
def chatbot():
    """AI Chatbot endpoint using Gemini 2.0 Flash"""
    try:
        data = request.json
        user_message = data.get('message', '')
        file_id = data.get('file_id')
        api_key = data.get('api_key')
        
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
        
        if not api_key:
            return jsonify({'error': 'API key is required'}), 400
        
        # Configure Gemini
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Build context
        context = """You are an intelligent data analysis assistant for a Flask-based data analysis dashboard. 
        Your role is to help users understand the project and perform quick data analysis.
        
        Project Features:
        - CSV file upload and analysis
        - Missing value imputation (Mean, Median, Mode, Forward Fill, Backward Fill)
        - Categorical encoding (One-Hot, Label, Frequency, Target)
        - Data visualization (Histogram, Scatter, Bar, Pie, Box, Line, Heatmap, etc.)
        - PDF report generation
        - Data preview after transformations
        
        When users ask about the project, explain these features clearly.
        When users ask for data analysis, provide insights based on their questions."""
        
        # If user has uploaded data, add dataset context
        if file_id and session_exists(file_id):
            session_data = load_session(file_id)
            df = session_data['dataframe']
            analysis = session_data.get('analysis', {})
            
            dataset_info = f"""
            
            Current Dataset Information:
            - File: {session_data.get('filename', 'Unknown')}
            - Rows: {len(df):,}
            - Columns: {len(df.columns)}
            - Column Names: {', '.join(df.columns.tolist())}
            - Numerical Columns: {analysis.get('numerical_columns', 0)}
            - Categorical Columns: {analysis.get('categorical_columns', 0)}
            - Missing Values: {analysis.get('missing_values', 0)}
            
            First few rows of data:
            {df.head(5).to_string()}
            
            Column Data Types:
            {df.dtypes.to_string()}
            """
            context += dataset_info
        
        # Generate response
        full_prompt = f"{context}\n\nUser Question: {user_message}\n\nAssistant:"
        response = model.generate_content(full_prompt)
        
        return jsonify({
            'response': response.text,
            'has_data': file_id is not None and session_exists(file_id)
        })
    
    except Exception as e:
        return jsonify({'error': f'Chatbot error: {str(e)}'}), 500

if __name__ == '__main__':
    print("Starting Data Analysis Dashboard...")
    print("Access the application at: http://127.0.0.1:5000")
    app.run(debug=True, port=5000)

