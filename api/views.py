import cv2
import numpy as np
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import math

@api_view(['POST'])
def measure_body(request):
    try:
        # Height check
        height_cm = request.POST.get('height_cm')
        if not height_cm:
            return Response({'error': 'Please provide your height in cm'}, status=400)
        
        height_cm = float(height_cm)
        
        # Image check
        if 'image' not in request.FILES:
            return Response({'error': 'Please upload an image'}, status=400)
        
        image_file = request.FILES['image']
        file_path = default_storage.save('temp/' + image_file.name, ContentFile(image_file.read()))
        full_path = default_storage.path(file_path)
        
        # OpenCV Processing (NO MEDIAPIPE)
        image = cv2.imread(full_path)
        if image is None:
            return Response({'error': 'Invalid image'}, status=400)
        
        h, w = image.shape[:2]
        
        # Convert to grayscale for processing
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Use Haar Cascade for upper body detection (OpenCV built-in)
        upperbody_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_upperbody.xml')
        
        # Detect upper body
        bodies = upperbody_cascade.detectMultiScale(gray, 1.1, 4)
        
        if len(bodies) == 0:
            # Agar upperbody na mile to poora image consider karo
            x, y, bw, bh = 0, 0, w, h
        else:
            # Sab se bada body part lelo
            x, y, bw, bh = max(bodies, key=lambda b: b[2]*b[3])
        
        # === MEASUREMENTS (Pixel Based) ===
        shoulder_width_px = bw * 0.8  # Body width ka 80%
        chest_px = bw * 0.9
        waist_px = bw * 0.75
        hip_px = bw * 0.85
        
        # Height in pixels (assume body is 60% of total height in image)
        height_px = bh / 0.6
        
        # Calibration: CM conversion
        pixel_to_cm = height_cm / height_px
        
        measurements = {
            'chest_cm': round(chest_px * pixel_to_cm, 1),
            'shoulder_cm': round(shoulder_width_px * pixel_to_cm, 1),
            'sleeve_cm': round((height_cm * 0.3), 1),  # Standard 30% of height
            'waist_cm': round(waist_px * pixel_to_cm, 1),
            'hip_cm': round(hip_px * pixel_to_cm, 1),
        }
        
        # Body Shape Logic
        waist_hip = measurements['waist_cm'] / measurements['hip_cm']
        if waist_hip < 0.85:
            shape = "Hourglass"
        elif measurements['shoulder_cm'] > measurements['hip_cm']:
            shape = "Inverted Triangle"
        elif waist_hip > 0.95:
            shape = "Apple"
        else:
            shape = "Rectangle"
        
        # Size
        chest = measurements['chest_cm']
        if chest < 88: size = "S"
        elif chest < 96: size = "M"
        elif chest < 104: size = "L"
        elif chest < 112: size = "XL"
        else: size = "XXL"
        
        # Cleanup
        default_storage.delete(file_path)
        
        return Response({
            'success': True,
            'measurements': measurements,
            'body_shape': shape,
            'recommended_size': size,
            'method': 'opencv_only',
            'note': 'Using OpenCV detection (Install MediaPipe for better accuracy)'
        })
        
    except Exception as e:
        if 'file_path' in locals():
            default_storage.delete(file_path)
        return Response({'error': str(e)}, status=500)