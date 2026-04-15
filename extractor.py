import pdfplumber
import pandas as pd
import re
import logging
from typing import List, Dict, Any

logging.basicConfig(level=logging.INFO)

def extract_text(pdf_path: str) -> str:
    """Extract text from PDF using pdfplumber."""
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

def segment_students(text: str) -> List[str]:
    """Segment text into student blocks using separators."""
    separator = "------------------------------------------------------------------------------------------------------------------------------------"
    blocks = re.split(separator, text)
    # Filter out empty blocks and headers
    student_blocks = []
    for block in blocks:
        block = block.strip()
        if block and not block.startswith("12/07/2024") and not block.startswith("0069"):
            student_blocks.append(block)
    return student_blocks

def parse_student_block(block: str) -> Dict[str, Any]:
    """Parse a student block to extract student info and marks."""
    lines = block.split('\n')
    student_info = {}
    marks = []
    found_student = False

    for line in lines:
        line = line.strip()
        if not found_student and re.match(r'^\d{6}', line):
            # Student line: seat name(2 words) mother(2 words) sex prno sem app rr stat
            parts = line.split()
            if len(parts) >= 10:
                student_info = {
                    'seat_no': parts[0],
                    'student_name': ' '.join(parts[1:3]),
                    'mother_name': ' '.join(parts[3:5]),
                    'sex': parts[5],
                    'pr_no': parts[6],
                    'sem': parts[7],
                    'app': parts[8],
                    'rr': parts[9],
                    'stat': ' '.join(parts[10:]) if len(parts) > 10 else ''
                }
            found_student = True
            continue  # skip student line for marks

        if found_student and re.match(r'^\d{5}', line):
            # Marks line: subject : internal external total grade credit
            parts = re.split(r'\s+', line)
            if len(parts) >= 7 and parts[1] == ':':
                subject = parts[0]
                internal = parts[2]
                external = parts[3]
                total = parts[4]
                grade = parts[5]
                credit = parts[6] if len(parts) > 6 else ''
                marks.append({
                    'subject': subject,
                    'internal': internal,
                    'external': external,
                    'total': total,
                    'grade': grade,
                    'credit': credit
                })

    # Parse SGPA/CGPA if present
    sgpa_match = re.search(r'SGPA : \((1)\) (\d+\.\d+)\(2\) (\d+\.\d+)\(3\) (\d+\.\d+)\(4\) (\d+\.\d+)', block)
    if sgpa_match:
        student_info['sgpa'] = {
            'sem1': sgpa_match.group(2),
            'sem2': sgpa_match.group(3),
            'sem3': sgpa_match.group(4),
            'sem4': sgpa_match.group(5)
        }

    cgpa_match = re.search(r'CGPA : (\d+\.\d+)', block)
    if cgpa_match:
        student_info['cgpa'] = cgpa_match.group(1)

    final_grade_match = re.search(r'FINAL GRADE : ([A-Z\+]+)', block)
    if final_grade_match:
        student_info['final_grade'] = final_grade_match.group(1)

    result_match = re.search(r'RESULT : (PASS|FAIL)', block)
    if result_match:
        student_info['result'] = result_match.group(1)
    else:
        student_info['result'] = 'UNKNOWN'

    student_info['marks'] = marks
    return student_info

def clean_mark(mark: str) -> str:
    """Clean marks by removing symbols and converting AA to 0 for calculations."""
    return re.sub(r'[*$#&@!]', '', mark).replace('AA', '0')

def validate_student(student: Dict[str, Any]) -> Dict[str, Any]:
    """Validate student data."""
    errors = []
    total_marks = 0
    max_marks = len(student['marks']) * 100  # Assume 100 max per subject
    final_result = 'PASS'
    
    for mark in student['marks']:
        try:
            internal_clean = clean_mark(mark['internal'])
            external_clean = clean_mark(mark['external'])
            total_clean = clean_mark(mark['total'])
            
            internal = float(internal_clean)
            external = float(external_clean)
            total = float(total_clean)
            
            # Check if internal + external == total (approx)
            if abs(internal + external - total) > 0.5:
                errors.append(f"Subject {mark['subject']}: Internal + External != Total")
            
            total_marks += total
            
            # Check if grade indicates fail
            if mark['grade'] in ['F', 'FF']:
                final_result = 'FAIL'
                
        except ValueError:
            errors.append(f"Subject {mark['subject']}: Invalid marks")

    # Check overall result
    if student.get('result') == 'FAIL':
        final_result = 'FAIL'

    if 'cgpa' in student:
        cgpa = float(student['cgpa'])
        if not (0 <= cgpa <= 10):
            errors.append("Invalid CGPA range")

    student['validation_errors'] = errors
    student['status'] = 'VALID' if not errors else 'REVIEW'
    student['total_marks'] = total_marks
    student['percentage'] = (total_marks / max_marks * 100) if max_marks > 0 else 0
    student['final_result'] = final_result
    return student

def export_to_csv(students: List[Dict[str, Any]], output_path: str):
    """Export students to CSV."""
    # Flatten for CSV
    rows = []
    for student in students:
        row = {
            'Seat_No': student['seat_no'],
            'Student_Name': student['student_name'],
            'Mother_Name': student['mother_name'],
            'Sex': student['sex'],
            'PR_No': student['pr_no'],
            'Semester': student['sem'],
            'Result': student['result'],
            'Status': student['status'],
            'Validation_Errors': '; '.join(student['validation_errors']) if student['validation_errors'] else '',
            'CGPA': student.get('cgpa', ''),
            'Final_Grade': student.get('final_grade', ''),
            'SGPA_Sem1': student.get('sgpa', {}).get('sem1', ''),
            'SGPA_Sem2': student.get('sgpa', {}).get('sem2', ''),
            'SGPA_Sem3': student.get('sgpa', {}).get('sem3', ''),
            'SGPA_Sem4': student.get('sgpa', {}).get('sem4', ''),
        }
        # Add marks as columns, but since variable, add as JSON string for now
        row['Marks'] = str(student['marks'])
        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)

def main(pdf_path: str, output_csv: str):
    """Main extraction function."""
    logging.info("Starting extraction...")
    text = extract_text(pdf_path)
    blocks = segment_students(text)
    students = []
    for block in blocks:
        student = parse_student_block(block)
        if 'seat_no' in student:
            student = validate_student(student)
            students.append(student)
    export_to_csv(students, output_csv)
    logging.info(f"Extracted {len(students)} students to {output_csv}")

def extract_students_from_pdf(pdf_path: str) -> tuple[List[Dict[str, Any]], set[str]]:
    """Extract and validate students from PDF."""
    text = extract_text(pdf_path)
    blocks = segment_students(text)
    students = []
    subjects = set()
    for block in blocks:
        student = parse_student_block(block)
        if 'seat_no' in student:
            student = validate_student(student)
            students.append(student)
            for mark in student['marks']:
                subjects.add(mark['subject'])
    return students, subjects

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        print("Usage: python extractor.py <pdf_path> <output_csv>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])