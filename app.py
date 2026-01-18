"""
PNG to SVG Converter - Web Application
A tool to convert raster images (PNG, JPG) to vector SVG with auto-optimization.
"""

from flask import Flask, render_template, request, jsonify, send_file, after_this_request
import os
import sys
import tempfile
import uuid
from threading import Lock
import json

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image
import numpy as np
from vtracer import convert_image_to_svg_py
import cv2
import cairosvg
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Store job status
jobs = {}
jobs_lock = Lock()


# =============================================================================
# QUALITY EVALUATION
# =============================================================================

def svg_to_png(svg_path: str, output_path: str, width: int = None):
    """Convert SVG to PNG for comparison."""
    try:
        cairosvg.svg2png(url=svg_path, write_to=output_path, output_width=width)
    except:
        from PIL import Image
        Image.new('RGB', (100, 100), color='white').save(output_path)


def evaluate_quality(original_path: str, svg_path: str) -> dict:
    """Evaluate the quality of vectorized image."""
    original_img = Image.open(original_path)
    if original_img.mode != 'RGB':
        original_img = original_img.convert('RGB')
    
    temp_png = tempfile.mktemp(suffix='.png')
    svg_to_png(svg_path, temp_png, width=original_img.width)
    
    vector_img = Image.open(temp_png)
    if vector_img.mode != 'RGB':
        vector_img = vector_img.convert('RGB')
    if vector_img.size != original_img.size:
        vector_img = vector_img.resize(original_img.size)
    
    original_np = np.array(original_img)
    vector_np = np.array(vector_img)
    
    results = {}
    try:
        results['ssim'] = float(ssim(original_np, vector_np, multichannel=True, channel_axis=2, data_range=255))
    except:
        results['ssim'] = 0.0
    
    try:
        results['psnr'] = float(psnr(original_np, vector_np, data_range=255))
    except:
        results['psnr'] = 0.0
    
    try:
        results['mse'] = float(np.mean((original_np.astype(float) - vector_np.astype(float)) ** 2))
    except:
        results['mse'] = float('inf')
    
    # Calculate score
    ssim_val = results.get('ssim', 0)
    psnr_val = results.get('psnr', 0)
    
    if ssim_val >= 0.94:
        score = ssim_val * 100
    else:
        score = ssim_val * 60 + min(psnr_val * 2.5, 25)
    
    results['score'] = max(0, min(100, score))
    
    try:
        os.remove(temp_png)
    except:
        pass
    
    return results


# =============================================================================
# CONVERSION
# =============================================================================

def convert_image(input_path: str, output_path: str, preset: str = 'balanced') -> dict:
    """Convert image to SVG with specified preset."""
    
    presets = {
        'clean': {'cp': 3, 'fs': 15, 'ct': 60, 'lt': 12, 'ld': 20, 'scale': 2},
        'balanced': {'cp': 5, 'fs': 6, 'ct': 45, 'lt': 5, 'ld': 10, 'scale': 2},
        'detailed': {'cp': 6, 'fs': 2, 'ct': 30, 'lt': 3, 'ld': 4, 'scale': 3},
        'ultra': {'cp': 8, 'fs': 1, 'ct': 20, 'lt': 2, 'ld': 2, 'scale': 3}
    }
    
    params = presets.get(preset, presets['balanced'])
    
    # Load and process image
    with Image.open(input_path) as img:
        scale = params['scale']
        if img.width > 3000:
            scale = max(1, scale // 2)
        
        if scale > 1:
            new_size = (int(img.width * scale), int(img.height * scale))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
        
        temp_png = tempfile.mktemp(suffix='.png')
        img.save(temp_png, 'PNG')
    
    # Convert to SVG
    convert_image_to_svg_py(
        temp_png, output_path,
        colormode='color',
        hierarchical='stacked',
        mode='spline',
        filter_speckle=params['fs'],
        color_precision=params['cp'],
        layer_difference=params['ld'],
        corner_threshold=params['ct'],
        length_threshold=params['lt'],
        max_iterations=10,
        splice_threshold=45,
        path_precision=4
    )
    
    # Clean up
    try:
        os.remove(temp_png)
    except:
        pass
    
    # Get file size
    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    
    return {'preset': preset, 'file_size_mb': round(file_size_mb, 2)}


# =============================================================================
# ROUTES
# =============================================================================

@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')


@app.route('/api/convert', methods=['POST'])
def api_convert():
    """Convert image to SVG."""
    
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Check file extension
    allowed_extensions = {'.png', '.jpg', '.jpeg', '.PNG', '.JPG', '.JPEG'}
    if not any(file.filename.endswith(ext) for ext in allowed_extensions):
        return jsonify({'error': 'Invalid file type. Use PNG, JPG, or JPEG.'}), 400
    
    # Get parameters
    preset = request.form.get('preset', 'balanced')
    evaluate = request.form.get('evaluate', 'true').lower() == 'true'
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    # Save uploaded file
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{job_id}_{file.filename}")
    file.save(input_path)
    
    # Output path
    output_filename = f"{job_id}.svg"
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
    
    try:
        # Update job status
        with jobs_lock:
            jobs[job_id] = {'status': 'processing', 'progress': 0}
        
        # Convert image
        result = convert_image(input_path, output_path, preset)
        
        # Evaluate quality if requested
        metrics = None
        if evaluate:
            metrics = evaluate_quality(input_path, output_path)
        
        # Update job status
        with jobs_lock:
            jobs[job_id] = {
                'status': 'completed',
                'progress': 100,
                'output_file': output_filename,
                'metrics': metrics,
                'result': result
            }
        
        return jsonify({
            'job_id': job_id,
            'status': 'completed',
            'output_file': output_filename,
            'metrics': metrics,
            'result': result
        })
        
    except Exception as e:
        # Update job status with error
        with jobs_lock:
            jobs[job_id] = {
                'status': 'error',
                'error': str(e)
            }
        
        return jsonify({'error': str(e)}), 500


@app.route('/api/status/<job_id>')
def api_status(job_id):
    """Get job status."""
    with jobs_lock:
        job = jobs.get(job_id)
    
    if job is None:
        return jsonify({'error': 'Job not found'}), 404
    
    return jsonify(job)


@app.route('/download/<filename>')
def download(filename):
    """Download converted SVG file."""
    return send_file(
        os.path.join(app.config['OUTPUT_FOLDER'], filename),
        as_attachment=True,
        mimetype='image/svg+xml'
    )


@app.route('/api/presets')
def api_presets():
    """Get available presets."""
    return jsonify({
        'presets': [
            {'id': 'clean', 'name': 'Clean', 'description': '最小细节，扁平设计（最小文件）'},
            {'id': 'balanced', 'name': 'Balanced', 'description': '平衡模式（推荐）'},
            {'id': 'detailed', 'name': 'Detailed', 'description': '高细节，复杂图像'},
            {'id': 'ultra', 'name': 'Ultra', 'description': '超高质量（最大文件）'}
        ]
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
