"""Quick exploration of GazeBase v2.0 data format"""
import zipfile
from collections import Counter

ZIP_PATH = r'c:\Users\kolsu\Downloads\GazeDrivenAdEffectivenessDashboard\CNN_model\GazeBase_v2_0\Round_1\Subject_1001.zip'
z = zipfile.ZipFile(ZIP_PATH)

# Check Fixation task
files_to_check = [
    'S1/S1_Fixations/S_1001_S1_FXS.csv',
    'S1/S1_Horizontal_Saccades/S_1001_S1_HSS.csv',
    'S1/S1_Reading/S_1001_S1_TEX.csv',
    'S1/S1_Random_Saccades/S_1001_S1_RAN.csv',
]

for fname in files_to_check:
    print(f"\n{'='*60}")
    print(f"FILE: {fname}")
    print(f"{'='*60}")
    
    content = z.open(fname).read().decode()
    lines = content.strip().split('\n')
    header = lines[0].strip()
    cols = header.split(',')
    
    print(f"Header: {header}")
    print(f"Columns: {cols}")
    print(f"Total data rows: {len(lines)-1}")
    
    # Find lab column index
    if 'lab' in cols:
        lab_idx = cols.index('lab')
        labs = Counter()
        for line in lines[1:]:
            parts = line.strip().split(',')
            labs[parts[lab_idx]] += 1
        
        print(f"\nLabel distribution:")
        total = sum(labs.values())
        for k, v in sorted(labs.items()):
            print(f"  lab={k}: {v} ({v/total*100:.1f}%)")
    
    # Print first 5 data rows
    print(f"\nFirst 5 rows:")
    for line in lines[1:6]:
        print(f"  {line.strip()}")

z.close()
print("\n\nSampling rate: 1000 Hz (1ms per sample)")
print(f"Total files per subject per session: {len([e for e in zipfile.ZipFile(ZIP_PATH).namelist() if e.endswith('.csv')])}")
