import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def norm(v):
    new_str = str(v).strip().replace('\u00a0', '').lower()
    converted_str = new_str.replace(" ","_")
    return converted_str
    
