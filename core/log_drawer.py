from PIL import Image, ImageDraw
import base64
from io import BytesIO
import os
from datetime import datetime, timedelta

def draw_schedule_on_log(schedule_blocks, start_date):
    """
    Takes a list of schedule blocks:
    {
        'status': 'OFF_DUTY' | 'SLEEPER_BERTH' | 'DRIVING' | 'ON_DUTY_ND',
        'start_time': datetime,
        'end_time': datetime,
        'duration_hrs': float
    }
    Splits them into multiple days if necessary.
    Returns a list of base64 strings representing the images.
    """
    
    # Coordinate Map (Needs calibration)
    # X axis: 0 to 24 hours. Let's assume start X = 65, end X = 490
    GRID_START_X = 60
    GRID_END_X = 495
    GRID_WIDTH = GRID_END_X - GRID_START_X
    
    # Y axis for the 4 rows
    ROW_Y = {
        'OFF_DUTY': 130,
        'SLEEPER_BERTH': 155,
        'DRIVING': 180,
        'ON_DUTY_ND': 205
    }
    
    # Group blocks by day
    # A day is Midnight to Midnight.
    days = {}
    
    for block in schedule_blocks:
        cur_time = block['start_time']
        end_time = block['end_time']
        
        while cur_time < end_time:
            # Current day string
            day_str = cur_time.strftime("%Y-%m-%d")
            if day_str not in days:
                days[day_str] = []
                
            # Find end of the current day
            next_day = (cur_time + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            
            chunk_end = min(end_time, next_day)
            days[day_str].append({
                'status': block['status'],
                'start_time': cur_time,
                'end_time': chunk_end
            })
            
            cur_time = chunk_end
            
    images = []
    base_dir = os.path.dirname(os.path.dirname(__file__))
    img_path = os.path.join(base_dir, 'assets', 'blank-paper-log.png')
    
    for day_str, blocks in days.items():
        if not os.path.exists(img_path):
            break
            
        img = Image.open(img_path).convert("RGB")
        draw = ImageDraw.Draw(img)
        
        last_x = None
        last_y = None
        
        for block in blocks:
            # Calculate X start and end based on hour of day
            start_hour = block['start_time'].hour + block['start_time'].minute / 60.0
            end_hour = block['end_time'].hour + block['end_time'].minute / 60.0
            
            x1 = GRID_START_X + (start_hour / 24.0) * GRID_WIDTH
            x2 = GRID_START_X + (end_hour / 24.0) * GRID_WIDTH
            y = ROW_Y[block['status']]
            
            # Draw vertical line if moving from previous status
            if last_x is not None and last_y is not None:
                draw.line([(last_x, last_y), (x1, y)], fill="red", width=3)
                
            # Draw horizontal line for duration
            draw.line([(x1, y), (x2, y)], fill="red", width=3)
            
            last_x = x2
            last_y = y
            
        # Add Date text
        draw.text((10, 10), f"Date: {day_str}", fill="black")
        
        # Save to base64
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode('utf-8')
        images.append(img_str)
        
    return images
