// Data Analysis Dashboard - Main JavaScript
// Handles file upload, API communication, visualizations, and UI interactions

// Global state
let currentFileId = null;
let currentColumns = null;
let currentAnalysis = null;

// API Base URL
const API_BASE = window.location.origin;

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

function initializeApp() {
    setupFileUpload();
    setupNavigation();
    setupVisualizationControls();
    setupImputationControls();
    setupEncodingControls();
    setupPreviewControls();
    setupExportControls();
}

// ==================== FILE UPLOAD ====================

function setupFileUpload() {
    const fileInput = document.getElementById('fileInput');
    const uploadArea = document.getElementById('uploadArea');

    fileInput.addEventListener('change', handleFileSelect);

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragging');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragging');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragging');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
    // Reset file input to allow re-uploading same file
    e.target.value = '';
}

async function handleFile(file) {
    if (!file.name.toLowerCase().endsWith('.csv')) {
        showAlert('error', 'Please select a CSV file');
        return;
    }

    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const fileStatus = document.getElementById('fileStatus');

    fileName.textContent = file.name;
    fileStatus.textContent = 'Uploading...';
    fileInfo.style.display = 'block';

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            currentFileId = data.file_id;
            currentAnalysis = data.analysis;
            
            fileStatus.textContent = 'Upload successful! ✓';
            
            // Update overview section
            updateOverview(data.analysis);
            
            // Fetch column info for other sections
            await fetchColumnInfo();
            
            // Fetch encoding recommendations
            await fetchEncodingRecommendations();
            
            // Load data preview
            await loadDataPreview();
            
            // Navigate to overview section
            setTimeout(() => {
                navigateToSection('overview');
            }, 500);
        } else {
            fileStatus.textContent = 'Upload failed';
            showAlert('error', data.error || 'Upload failed');
        }
    } catch (error) {
        fileStatus.textContent = 'Upload failed';
        showAlert('error', `Upload error: ${error.message}`);
    }
}

// ==================== NAVIGATION ====================

function setupNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const section = item.dataset.section;
            navigateToSection(section);
        });
    });
}

function navigateToSection(sectionName) {
    // Update active nav item
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });
    document.querySelector(`[data-section="${sectionName}"]`).classList.add('active');

    // Show corresponding section
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });
    document.getElementById(`${sectionName}-section`).classList.add('active');

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ==================== OVERVIEW ====================

function updateOverview(analysis) {
    document.getElementById('totalRows').textContent = analysis.total_rows.toLocaleString();
    document.getElementById('totalColumns').textContent = analysis.total_columns;
    document.getElementById('missingValues').textContent = analysis.missing_values.toLocaleString();
    document.getElementById('numericalCols').textContent = analysis.numerical_columns;
    document.getElementById('categoricalCols').textContent = analysis.categorical_columns;
    document.getElementById('memoryUsage').textContent = analysis.memory_usage;
}

async function fetchColumnInfo() {
    if (!currentFileId) return;

    try {
        const response = await fetch(`${API_BASE}/columns/${currentFileId}`);
        const data = await response.json();

        if (response.ok) {
            currentColumns = data;
            displayColumnDetails(data);
            populateColumnSelects(data);
            populateImputationColumns(data);
        }
    } catch (error) {
        console.error('Error fetching column info:', error);
    }
}

function displayColumnDetails(columnInfo) {
    const columnList = document.getElementById('columnList');
    const columnTableBody = document.getElementById('columnTableBody');
    
    if (columnList) columnList.innerHTML = '';
    if (columnTableBody) columnTableBody.innerHTML = '';
    
    // Track missing values
    let missingColumns = [];
    let numericalColumns = [];

    Object.entries(columnInfo).forEach(([colName, info]) => {
        // Add to table in overview section
        if (columnTableBody) {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><strong>${colName}</strong></td>
                <td><span class="badge badge-${info.type === 'numerical' ? 'primary' : 'secondary'}">${info.type}</span></td>
                <td>${info.missing}</td>
                <td>${info.unique}</td>
            `;
            columnTableBody.appendChild(row);
        }
        
        // Track columns with missing values
        if (info.missing > 0) {
            missingColumns.push({ name: colName, missing: info.missing });
        }
        
        // Track numerical columns for descriptive stats
        if (info.type === 'numerical') {
            numericalColumns.push({ name: colName, info: info });
        }
        
        // Add to column list (for other sections if needed)
        if (columnList) {
            const div = document.createElement('div');
            div.className = 'column-item';
            div.innerHTML = `
                <span class="column-name">${colName}</span>
                <span class="column-type ${info.type}">${info.type}</span>
            `;
            columnList.appendChild(div);
        }
    });
    
    // Display missing values summary
    displayMissingValuesSummary(missingColumns);
    
    // Display descriptive statistics
    displayDescriptiveStats(numericalColumns);
}

function displayMissingValuesSummary(missingColumns) {
    const summaryDiv = document.querySelector('.missing-summary');
    if (!summaryDiv) return;
    
    if (missingColumns.length === 0) {
        summaryDiv.innerHTML = `
            <div class="alert alert-success">
                <strong>No Missing Values</strong><br>
                All columns are complete with no missing data.
            </div>
        `;
        return;
    }
    
    const totalMissing = missingColumns.reduce((sum, col) => sum + col.missing, 0);
    
    summaryDiv.innerHTML = `
        <div class="alert alert-warning">
            <strong>Missing Values Detected</strong><br>
            Found missing values in ${missingColumns.length} column(s), totaling ${totalMissing} missing values.
        </div>
        <div class="missing-columns-list">
            <h4>Affected Columns:</h4>
            ${missingColumns.map(col => `
                <div class="missing-column-item">
                    <strong>${col.name}</strong>: ${col.missing} missing values
                </div>
            `).join('')}
        </div>
    `;
}

function displayDescriptiveStats(numericalColumns) {
    const statsContainer = document.getElementById('statsContainer');
    const statsSection = document.getElementById('descriptiveStats');
    
    if (!statsContainer || !statsSection) return;
    
    if (numericalColumns.length === 0) {
        statsSection.style.display = 'none';
        return;
    }
    
    statsSection.style.display = 'block';
    statsContainer.innerHTML = '';
    
    numericalColumns.forEach(({ name, info }) => {
        const statsCard = document.createElement('div');
        statsCard.className = 'stats-card';
        statsCard.innerHTML = `
            <h4>${name}</h4>
            <table class="stats-table">
                <tr>
                    <td><strong>Statistic</strong></td>
                    <td><strong>Value</strong></td>
                </tr>
                <tr>
                    <td>Count</td>
                    <td>${info.count ? info.count.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>Mean</td>
                    <td>${info.mean ? info.mean.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>Std</td>
                    <td>${info.std ? info.std.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>Min</td>
                    <td>${info.min ? info.min.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>25%</td>
                    <td>${info.q25 ? info.q25.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>50% (Median)</td>
                    <td>${info.median ? info.median.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>75%</td>
                    <td>${info.q75 ? info.q75.toFixed(4) : 'N/A'}</td>
                </tr>
                <tr>
                    <td>Max</td>
                    <td>${info.max ? info.max.toFixed(4) : 'N/A'}</td>
                </tr>
            </table>
        `;
        statsContainer.appendChild(statsCard);
    });
}

// ==================== VISUALIZATION ====================

function setupVisualizationControls() {
    // Visualization button selection
    document.querySelectorAll('.viz-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            // Remove active class from all buttons
            document.querySelectorAll('.viz-btn').forEach(b => b.classList.remove('active'));
            // Add active class to clicked button
            btn.classList.add('active');
            // Get visualization type
            const vizType = btn.dataset.viz;
            
            // Update column visibility based on viz type
            handleVizTypeChange(vizType);
        });
    });
    
    const generateBtn = document.getElementById('generateVizBtn');
    generateBtn.addEventListener('click', generateVisualization);
}

function handleVizTypeChange(vizType) {
    const columnSelection = document.getElementById('columnSelection');
    const xColumnGroup = document.getElementById('xColumnGroup');
    const yColumnGroup = document.getElementById('yColumnGroup');

    // Show column selection area
    if (columnSelection) columnSelection.style.display = 'block';

    // Reset visibility
    if (yColumnGroup) yColumnGroup.style.display = 'none';

    // Show/hide column selects based on viz type
    const requiresY = ['scatter', 'line', 'bar', 'grouped_bar', 'grouped_box'];
    const noColumnsNeeded = ['heatmap', 'pairplot'];

    if (noColumnsNeeded.includes(vizType)) {
        if (xColumnGroup) xColumnGroup.style.display = 'none';
        if (columnSelection) columnSelection.style.display = 'block'; // Still show generate button
    } else {
        if (xColumnGroup) xColumnGroup.style.display = 'block';

        if (requiresY.includes(vizType)) {
            if (yColumnGroup) yColumnGroup.style.display = 'block';
        }
    }
    
    // Filter columns based on visualization type
    filterColumnsByVizType(vizType);
}

function populateColumnSelects(columnInfo) {
    const xColumn = document.getElementById('vizXColumn');
    const yColumn = document.getElementById('vizYColumn');
    const vizTypeSelect = document.getElementById('vizType');

    // Clear existing options
    [xColumn, yColumn].forEach(select => {
        if (select) {
            select.innerHTML = '<option value="">Select column...</option>';
            // Store all columns with their types as data attributes
            Object.entries(columnInfo).forEach(([colName, info]) => {
                const option = document.createElement('option');
                option.value = colName;
                option.textContent = colName;
                option.dataset.type = info.type;
                select.appendChild(option);
            });
        }
    });
    
    // Re-apply filter if a visualization type is already selected
    if (vizTypeSelect && vizTypeSelect.value) {
        filterColumnsByVizType(vizTypeSelect.value);
    }
}

function filterColumnsByVizType(vizType) {
    const xColumn = document.getElementById('vizXColumn');
    const yColumn = document.getElementById('vizYColumn');
    
    // Define which viz types need specific column types
    const numericalOnly = ['histogram', 'box', 'scatter', 'line', 'heatmap', 'pairplot'];
    const categoricalOnly = ['bar', 'pie'];
    
    [xColumn, yColumn].forEach(select => {
        if (!select) return;
        
        Array.from(select.options).forEach((option, index) => {
            if (index === 0) return; // Skip the "Select column..." option
            
            const colType = option.dataset.type;
            
            if (numericalOnly.includes(vizType)) {
                option.style.display = colType === 'numerical' ? '' : 'none';
            } else if (categoricalOnly.includes(vizType)) {
                option.style.display = colType === 'categorical' ? '' : 'none';
            } else {
                option.style.display = ''; // Show all for other types
            }
        });
    });
}
async function generateVisualization() {
    // Get active viz button
    const activeBtn = document.querySelector('.viz-btn.active');
    if (!activeBtn) {
        showAlert('error', 'Please select a visualization type');
        return;
    }
    
    const vizType = activeBtn.dataset.viz;
    const xColumn = document.getElementById('vizXColumn')?.value;
    const yColumn = document.getElementById('vizYColumn')?.value;

    if (!currentFileId) {
        showAlert('error', 'Please upload a file first');
        return;
    }

    const requiresX = !['heatmap', 'pairplot'].includes(vizType);
    const requiresY = ['scatter', 'line', 'bar', 'grouped_bar', 'grouped_box'].includes(vizType);

    if (requiresX && !xColumn) {
        showAlert('error', 'Please select X column');
        return;
    }

    if (requiresY && !yColumn) {
        showAlert('error', 'Please select Y column');
        return;
    }

    const generateBtn = document.getElementById('generateVizBtn');
    const originalText = generateBtn.textContent;
    generateBtn.innerHTML = '<span class="loading"></span> Generating...';
    generateBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/visualize`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                file_id: currentFileId,
                viz_type: vizType,
                x_column: xColumn || null,
                y_column: yColumn || null
            })
        });

        const data = await response.json();

        if (response.ok) {
            displayVisualization(data.figure, vizType);
        } else {
            showAlert('error', data.error || 'Failed to generate visualization');
        }
    } catch (error) {
        showAlert('error', `Error: ${error.message}`);
    } finally {
        generateBtn.textContent = originalText;
        generateBtn.disabled = false;
    }
}

function displayVisualization(figureJson, vizType) {
    const display = document.getElementById('visualizationDisplay');
    
    // Clear previous content
    display.innerHTML = '';

    // Create header with download buttons
    const header = document.createElement('div');
    header.className = 'viz-header';
    header.innerHTML = `
        <div class="viz-title">${getVizTypeName(vizType)}</div>
        <div class="viz-actions">
            <button class="btn btn-secondary" onclick="downloadPlotlyHTML()">
                📥 Download HTML
            </button>
        </div>
    `;
    display.appendChild(header);

    // Create plotly container
    const plotDiv = document.createElement('div');
    plotDiv.id = 'plotlyDiv';
    display.appendChild(plotDiv);

    // Render Plotly chart
    try {
        // Check if figureJson is already an object or needs parsing
        const figure = typeof figureJson === 'string' ? JSON.parse(figureJson) : figureJson;
        
        Plotly.newPlot('plotlyDiv', figure.data, figure.layout, {
            responsive: true,
            displayModeBar: true,
            displaylogo: false,
            modeBarButtonsToRemove: ['sendDataToCloud']
        });
    } catch (error) {
        console.error('Error rendering visualization:', error);
        showAlert('error', `Failed to render visualization: ${error.message}`);
    }
}

function getVizTypeName(vizType) {
    const names = {
        'histogram': 'Histogram',
        'box': 'Box Plot',
        'scatter': 'Scatter Plot',
        'line': 'Line Chart',
        'bar': 'Bar Chart',
        'heatmap': 'Correlation Heatmap',
        'violin': 'Violin Plot',
        'scatter_3d': '3D Scatter Plot',
        'surface_3d': '3D Surface Plot',
        'pairplot': 'Pair Plot Matrix',
        'pie': 'Pie Chart',
        'count': 'Count Plot'
    };
    return names[vizType] || vizType;
}

function downloadPlotlyHTML() {
    const plotDiv = document.getElementById('plotlyDiv');
    if (!plotDiv) return;

    Plotly.downloadImage(plotDiv, {
        format: 'html',
        filename: `visualization_${Date.now()}`
    }).catch(() => {
        // Fallback: use toImage
        Plotly.toImage(plotDiv, {
            format: 'png',
            width: 1200,
            height: 800
        }).then(dataUrl => {
            const link = document.createElement('a');
            link.download = `visualization_${Date.now()}.png`;
            link.href = dataUrl;
            link.click();
        });
    });
}

// ==================== IMPUTATION ====================

function setupImputationControls() {
    // Strategy card selection
    document.querySelectorAll('.strategy-card').forEach(card => {
        card.addEventListener('click', () => {
            // Remove selected class from all cards
            document.querySelectorAll('.strategy-card').forEach(c => c.classList.remove('selected'));
            // Add selected class to clicked card
            card.classList.add('selected');
            // Update hidden input with strategy
            const strategy = card.dataset.strategy;
            document.getElementById('imputationStrategy').value = strategy;
        });
    });

    // Select All checkbox
    const selectAllCheckbox = document.getElementById('selectAllColumns');
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', (e) => {
            const checkboxes = document.querySelectorAll('.column-checkbox');
            checkboxes.forEach(checkbox => {
                checkbox.checked = e.target.checked;
            });
        });
    }

    const imputeBtn = document.getElementById('imputeBtn');
    imputeBtn.addEventListener('click', performImputation);
}

function populateImputationColumns(columnInfo) {
    const container = document.getElementById('columnList');
    if (!container) return;
    
    container.innerHTML = '';

    Object.entries(columnInfo).forEach(([colName, info]) => {
        const div = document.createElement('div');
        div.className = 'form-check';
        div.innerHTML = `
            <input class="form-check-input column-checkbox" type="checkbox" value="${colName}" id="col_${colName}">
            <label class="form-check-label" for="col_${colName}">
                ${colName} <span class="text-muted">(${info.type}, ${info.missing} missing)</span>
            </label>
        `;
        container.appendChild(div);
    });
}

async function performImputation() {
    if (!currentFileId) {
        showAlert('error', 'Please upload a file first');
        return;
    }

    const strategy = document.getElementById('imputationStrategy').value;
    if (!strategy) {
        showAlert('error', 'Please select an imputation strategy');
        return;
    }
    
    const checkboxes = document.querySelectorAll('.column-checkbox:checked');
    const columns = Array.from(checkboxes).map(cb => cb.value);

    if (columns.length === 0) {
        showAlert('error', 'Please select at least one column');
        return;
    }

    const imputeBtn = document.getElementById('imputeBtn');
    const originalText = imputeBtn.textContent;
    imputeBtn.innerHTML = '<span class="loading"></span> Processing...';
    imputeBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/impute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                file_id: currentFileId,
                strategy: strategy,
                columns: columns
            })
        });

        const data = await response.json();

        if (response.ok) {
            currentAnalysis = data.analysis;
            updateOverview(data.analysis);
            
            const reportDiv = document.getElementById('imputationReport');
            reportDiv.innerHTML = `
                <div class="alert alert-success">
                    <h4>✓ Imputation Successful</h4>
                    <p>${data.report}</p>
                </div>
            `;
            reportDiv.classList.add('show');

            showAlert('success', 'Imputation completed successfully');
        } else {
            showAlert('error', data.error || 'Imputation failed');
        }
    } catch (error) {
        showAlert('error', `Error: ${error.message}`);
    } finally {
        imputeBtn.textContent = originalText;
        imputeBtn.disabled = false;
    }
}

// ==================== ENCODING ====================

function setupEncodingControls() {
    const applyBtn = document.getElementById('applyEncodingBtn');
    if (applyBtn) {
        applyBtn.addEventListener('click', applyEncoding);
    }
}

async function fetchEncodingRecommendations() {
    if (!currentFileId) return;

    try {
        const response = await fetch(`${API_BASE}/encoding/recommendations/${currentFileId}`);
        const data = await response.json();

        if (response.ok) {
            displayEncodingRecommendations(data);
        }
    } catch (error) {
        console.error('Error fetching encoding recommendations:', error);
    }
}

function displayEncodingRecommendations(recommendations) {
    const container = document.getElementById('encodingRecommendations');
    const controlsContainer = document.getElementById('encodingControls');
    const columnsList = document.getElementById('encodingColumnsList');

    try {
        if (recommendations.message) {
            container.innerHTML = `<p class="text-muted">${recommendations.message}</p>`;
            controlsContainer.style.display = 'none';
            return;
        }

        if (!recommendations || Object.keys(recommendations).length === 0) {
            container.innerHTML = '<p class="text-muted">No categorical columns found for encoding</p>';
            controlsContainer.style.display = 'none';
            return;
        }

        let html = '<h3>📊 Encoding Recommendations</h3>';
        let controlsHtml = '';

        Object.entries(recommendations).forEach(([colName, info]) => {
        // Display recommendation card
        html += `
            <div class="encoding-card">
                <div class="encoding-card-header">
                    <span class="encoding-column-name">${colName}</span>
                </div>
                
                <div class="encoding-stats">
                    <div class="encoding-stat">
                        <div class="encoding-stat-label">Unique Values</div>
                        <div class="encoding-stat-value">${info.unique_count}</div>
                    </div>
                    <div class="encoding-stat">
                        <div class="encoding-stat-label">Cardinality</div>
                        <div class="encoding-stat-value">${(info.cardinality_ratio * 100).toFixed(1)}%</div>
                    </div>
                </div>
                
                <div class="encoding-recommendation">
                    <div class="encoding-recommendation-title">
                        ✨ Recommended: ${getTechniqueName(info.recommended_technique)}
                    </div>
                    <div class="encoding-recommendation-reason">
                        ${info.reason}
                    </div>
                </div>
            </div>
        `;

        // Add technique selector for each column
        controlsHtml += `
            <div class="encoding-card">
                <div class="encoding-card-header">
                    <span class="encoding-column-name">${colName}</span>
                    <span class="badge">${info.unique_count} unique values</span>
                    <label class="skip-encoding-checkbox">
                        <input type="checkbox" class="skip-encoding" data-column="${colName}" checked>
                        <span>Apply Encoding</span>
                    </label>
                </div>
                
                <div class="encoding-technique-selector" id="techniques_${colName}">
                    <label class="technique-option ${info.recommended_technique === 'one_hot_encoding' ? 'selected' : ''}">
                        <input type="radio" name="encoding_${colName}" value="one_hot_encoding" 
                            ${info.recommended_technique === 'one_hot_encoding' ? 'checked' : ''}>
                        <div class="technique-name">One-Hot Encoding</div>
                        <div class="technique-description">Creates binary columns for each category</div>
                    </label>
                    
                    <label class="technique-option ${info.recommended_technique === 'label_encoding' ? 'selected' : ''}">
                        <input type="radio" name="encoding_${colName}" value="label_encoding"
                            ${info.recommended_technique === 'label_encoding' ? 'checked' : ''}>
                        <div class="technique-name">Label Encoding</div>
                        <div class="technique-description">Assigns integer to each category</div>
                    </label>
                    
                    <label class="technique-option ${info.recommended_technique === 'frequency_encoding' ? 'selected' : ''}">
                        <input type="radio" name="encoding_${colName}" value="frequency_encoding"
                            ${info.recommended_technique === 'frequency_encoding' ? 'checked' : ''}>
                        <div class="technique-name">Frequency Encoding</div>
                        <div class="technique-description">Replaces with frequency/proportion</div>
                    </label>
                    
                    <label class="technique-option ${info.recommended_technique === 'target_encoding' ? 'selected' : ''}">
                        <input type="radio" name="encoding_${colName}" value="target_encoding"
                            ${info.recommended_technique === 'target_encoding' ? 'checked' : ''}>
                        <div class="technique-name">Target Encoding</div>
                        <div class="technique-description">Replaces with mean of target variable</div>
                    </label>
                </div>
                
                <div class="target-column-selector" id="target_selector_${colName}" style="display: ${info.recommended_technique === 'target_encoding' ? 'block' : 'none'}; margin-top: 10px;">
                    <label style="font-size: 0.9rem; color: #666; margin-bottom: 5px; display: block;">Select Target Column:</label>
                    <select class="target-column-select" id="target_col_${colName}" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;">
                        <option value="">Choose target column...</option>
                    </select>
                </div>
            </div>
        `;
        });

        container.innerHTML = html;
        columnsList.innerHTML = controlsHtml;
        controlsContainer.style.display = 'block';

        // Populate target column selectors with numerical columns from currentColumns
        Object.entries(recommendations).forEach(([colName, info]) => {
            const targetSelect = document.getElementById(`target_col_${colName}`);
            
            if (targetSelect && currentColumns) {
                // Add all numerical columns from currentColumns
                Object.entries(currentColumns).forEach(([targetColName, targetInfo]) => {
                    if (targetInfo.type === 'numerical' || targetInfo.is_numerical) {
                        const option = document.createElement('option');
                        option.value = targetColName;
                        option.textContent = targetColName;
                        targetSelect.appendChild(option);
                    }
                });
            }
        });

        // Add click handlers for technique options
        document.querySelectorAll('.technique-option').forEach(option => {
            option.addEventListener('click', function() {
                const radio = this.querySelector('input[type="radio"]');
                radio.checked = true;
                
                // Update selected state
                const name = radio.name;
                document.querySelectorAll(`input[name="${name}"]`).forEach(r => {
                    r.closest('.technique-option').classList.remove('selected');
                });
                this.classList.add('selected');
                
                // Show/hide target column selector based on technique
                const colName = name.replace('encoding_', '');
                const targetSelector = document.getElementById(`target_selector_${colName}`);
                if (targetSelector) {
                    targetSelector.style.display = radio.value === 'target_encoding' ? 'block' : 'none';
                }
            });
        });
        
        // Add handlers for skip encoding checkboxes
        document.querySelectorAll('.skip-encoding').forEach(checkbox => {
            checkbox.addEventListener('change', function() {
                const colName = this.dataset.column;
                const techniquesDiv = document.getElementById(`techniques_${colName}`);
                
                if (this.checked) {
                    // Enable encoding techniques
                    techniquesDiv.style.opacity = '1';
                    techniquesDiv.style.pointerEvents = 'auto';
                    techniquesDiv.querySelectorAll('input[type="radio"]').forEach(radio => {
                        radio.disabled = false;
                    });
                } else {
                    // Disable encoding techniques
                    techniquesDiv.style.opacity = '0.4';
                    techniquesDiv.style.pointerEvents = 'none';
                    techniquesDiv.querySelectorAll('input[type="radio"]').forEach(radio => {
                        radio.disabled = true;
                    });
                }
            });
        });
    
    } catch (error) {
        console.error('Error displaying encoding recommendations:', error);
        container.innerHTML = '<p class="text-danger">Error loading encoding recommendations</p>';
        controlsContainer.style.display = 'none';
    }
}

function getTechniqueName(technique) {
    const names = {
        'one_hot_encoding': 'One-Hot Encoding',
        'label_encoding': 'Label Encoding',
        'frequency_encoding': 'Frequency Encoding',
        'target_encoding': 'Target Encoding'
    };
    return names[technique] || technique;
}

async function applyEncoding() {
    if (!currentFileId) {
        showAlert('error', 'Please upload a file first');
        return;
    }

    // Collect encoding configuration
    const encodingConfig = {};
    
    document.querySelectorAll('[id^="encodingColumnsList"] .encoding-card').forEach(card => {
        const colName = card.querySelector('.encoding-column-name').textContent;
        const skipCheckbox = card.querySelector('.skip-encoding');
        
        // Only include if checkbox is checked (user wants to encode)
        if (skipCheckbox && skipCheckbox.checked) {
            const selectedRadio = card.querySelector('input[type="radio"]:checked');
            
            if (selectedRadio) {
                encodingConfig[colName] = {
                    technique: selectedRadio.value
                };
                
                // If target encoding, include target column
                if (selectedRadio.value === 'target_encoding') {
                    const targetSelect = document.getElementById(`target_col_${colName}`);
                    if (targetSelect && targetSelect.value) {
                        encodingConfig[colName].target_col = targetSelect.value;
                    } else {
                        showAlert('error', `Please select a target column for ${colName}`);
                        return;
                    }
                }
            }
        }
    });

    if (Object.keys(encodingConfig).length === 0) {
        showAlert('error', 'Please select at least one column to encode');
        return;
    }

    const applyBtn = document.getElementById('applyEncodingBtn');
    const originalText = applyBtn.textContent;
    applyBtn.innerHTML = '<span class="loading"></span> Encoding...';
    applyBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/encoding/apply`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                file_id: currentFileId,
                encoding_config: encodingConfig
            })
        });

        const data = await response.json();

        if (response.ok) {
            currentAnalysis = data.analysis;
            
            // First fetch updated column info (this updates the table)
            await fetchColumnInfo();
            
            // Then update overview stats
            updateOverview(data.analysis);
            
            // Refresh data preview after encoding
            await loadDataPreview();
            
            const reportDiv = document.getElementById('encodingReport');
            let reportHtml = '<h4>✓ Encoding Applied Successfully</h4>';
            
            Object.entries(data.report).forEach(([col, info]) => {
                reportHtml += `
                    <div class="encoding-result-item">
                        <div class="encoding-result-column">${col}</div>
                        <div class="encoding-result-details">
                            <strong>Technique:</strong> ${info.technique}<br>
                            ${info.new_columns ? `<strong>New Columns:</strong> ${info.num_new_columns} columns created<br>` : ''}
                            ${info.new_type ? `<strong>New Type:</strong> ${info.new_type}<br>` : ''}
                            ${info.description ? `<strong>Description:</strong> ${info.description}` : ''}
                        </div>
                    </div>
                `;
            });
            
            reportDiv.innerHTML = reportHtml;
            reportDiv.classList.add('show');

            showAlert('success', 'Encoding completed successfully');
        } else {
            showAlert('error', data.error || 'Encoding failed');
        }
    } catch (error) {
        showAlert('error', `Error: ${error.message}`);
    } finally {
        applyBtn.textContent = originalText;
        applyBtn.disabled = false;
    }
}

// ==================== DATA PREVIEW ====================

function setupPreviewControls() {
    const refreshBtn = document.getElementById('refreshPreviewBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', loadDataPreview);
    }
}

async function loadDataPreview() {
    if (!currentFileId) {
        showAlert('error', 'Please upload a file first');
        return;
    }
    
    const container = document.getElementById('dataPreviewContainer');
    const rowCount = document.getElementById('previewRowCount');
    const colCount = document.getElementById('previewColCount');
    
    container.innerHTML = '<p class="text-muted">Loading preview...</p>';
    
    try {
        const response = await fetch(`${API_BASE}/preview/${currentFileId}?rows=20`);
        const data = await response.json();
        
        if (response.ok) {
            rowCount.textContent = data.total_rows.toLocaleString();
            colCount.textContent = data.total_columns;
            
            // Create table
            let tableHtml = '<div class="table-responsive"><table class="preview-table">';
            
            // Header
            tableHtml += '<thead><tr>';
            data.columns.forEach(col => {
                tableHtml += `<th>${col}</th>`;
            });
            tableHtml += '</tr></thead>';
            
            // Body
            tableHtml += '<tbody>';
            data.rows.forEach(row => {
                tableHtml += '<tr>';
                row.forEach(cell => {
                    const cellValue = cell === null || cell === undefined ? 'null' : cell;
                    tableHtml += `<td>${cellValue}</td>`;
                });
                tableHtml += '</tr>';
            });
            tableHtml += '</tbody></table></div>';
            
            container.innerHTML = tableHtml;
        } else {
            container.innerHTML = `<p class="text-danger">Error: ${data.error}</p>`;
        }
    } catch (error) {
        container.innerHTML = `<p class="text-danger">Error loading preview: ${error.message}</p>`;
    }
}

// ==================== EXPORT ====================

function setupExportControls() {
    const pdfBtn = document.getElementById('downloadPDFBtn');
    const csvBtn = document.getElementById('downloadCSVBtn');

    pdfBtn.addEventListener('click', downloadPDFReport);
    csvBtn.addEventListener('click', downloadCSVSummary);
}

async function downloadPDFReport() {
    if (!currentFileId) {
        showAlert('error', 'Please upload a file first');
        return;
    }

    const btn = document.getElementById('downloadPDFBtn');
    const originalText = btn.textContent;
    btn.innerHTML = '<span class="loading"></span> Generating...';
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/report/${currentFileId}`);
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `analysis_report_${currentFileId}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            showAlert('success', 'PDF report downloaded successfully');
        } else {
            const data = await response.json();
            showAlert('error', data.error || 'Failed to generate report');
        }
    } catch (error) {
        showAlert('error', `Error: ${error.message}`);
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

async function downloadCSVSummary() {
    if (!currentFileId) {
        showAlert('error', 'Please upload a file first');
        return;
    }

    const btn = document.getElementById('downloadCSVBtn');
    const originalText = btn.textContent;
    btn.innerHTML = '<span class="loading"></span> Exporting...';
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/summary/${currentFileId}`);
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `summary_${currentFileId}.csv`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            showAlert('success', 'CSV summary exported successfully');
        } else {
            const data = await response.json();
            showAlert('error', data.error || 'Failed to export summary');
        }
    } catch (error) {
        showAlert('error', `Error: ${error.message}`);
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

// ==================== UTILITIES ====================

function showAlert(type, message) {
    // Remove existing alerts
    const existingAlerts = document.querySelectorAll('.alert');
    existingAlerts.forEach(alert => alert.remove());

    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.textContent = message;

    const mainContent = document.querySelector('.main-content');
    mainContent.insertBefore(alert, mainContent.firstChild);

    // Auto-remove after 5 seconds
    setTimeout(() => {
        alert.remove();
    }, 5000);
}

// ==================== CHATBOT ====================

let geminiApiKey = localStorage.getItem('gemini_api_key') || '';

// Setup chatbot controls
const chatbotToggle = document.getElementById('chatbotToggle');
const chatbotContainer = document.getElementById('chatbotContainer');
const chatbotClose = document.getElementById('chatbotClose');
const chatbotInput = document.getElementById('chatbotInput');
const chatbotSend = document.getElementById('chatbotSend');
const chatbotMessages = document.getElementById('chatbotMessages');
const apiKeySection = document.getElementById('apiKeySection');
const geminiApiKeyInput = document.getElementById('geminiApiKey');
const saveApiKeyBtn = document.getElementById('saveApiKey');

// Show/hide API key section based on saved key
if (geminiApiKey) {
    apiKeySection.classList.add('hidden');
} else {
    apiKeySection.classList.remove('hidden');
}

chatbotToggle.addEventListener('click', () => {
    chatbotContainer.classList.toggle('show');
});

chatbotClose.addEventListener('click', () => {
    chatbotContainer.classList.remove('show');
});

saveApiKeyBtn.addEventListener('click', () => {
    const key = geminiApiKeyInput.value.trim();
    if (key) {
        geminiApiKey = key;
        localStorage.setItem('gemini_api_key', key);
        apiKeySection.classList.add('hidden');
        addBotMessage('API Key saved! You can now ask me questions.');
    } else {
        alert('Please enter a valid API key');
    }
});

chatbotSend.addEventListener('click', sendChatMessage);
chatbotInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        sendChatMessage();
    }
});

async function sendChatMessage() {
    const message = chatbotInput.value.trim();
    if (!message) return;

    if (!geminiApiKey) {
        alert('Please save your Gemini API key first');
        apiKeySection.classList.remove('hidden');
        return;
    }

    // Add user message to chat
    addUserMessage(message);
    chatbotInput.value = '';

    // Show typing indicator
    const typingDiv = document.createElement('div');
    typingDiv.className = 'bot-message';
    typingDiv.innerHTML = '<p>Typing...</p>';
    typingDiv.id = 'typing-indicator';
    chatbotMessages.appendChild(typingDiv);
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;

    try {
        const response = await fetch(`${API_BASE}/chatbot`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                file_id: currentFileId,
                api_key: geminiApiKey
            })
        });

        const data = await response.json();

        // Remove typing indicator
        document.getElementById('typing-indicator')?.remove();

        if (response.ok) {
            addBotMessage(data.response);
        } else {
            addBotMessage(`Error: ${data.error}`);
        }
    } catch (error) {
        document.getElementById('typing-indicator')?.remove();
        addBotMessage(`Error: ${error.message}`);
    }
}

function addUserMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'user-message';
    messageDiv.innerHTML = `<p>${text}</p>`;
    chatbotMessages.appendChild(messageDiv);
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
}

function addBotMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'bot-message';
    messageDiv.innerHTML = `<p>${text}</p>`;
    chatbotMessages.appendChild(messageDiv);
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (currentFileId) {
        fetch(`${API_BASE}/cleanup/${currentFileId}`, { method: 'DELETE' });
    }
});

