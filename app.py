from flask import Flask, request, send_file, render_template
import io
import csv
from extractor import extract_students_from_pdf
import os

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('file')
    if not file or not file.filename.endswith('.pdf'):
        return 'Invalid file', 400

    # Save temp file
    temp_path = 'temp_upload.pdf'
    file.save(temp_path)

    try:
        students, subjects = extract_students_from_pdf(temp_path)

        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)

        # Sort subjects for consistent order
        sorted_subjects = sorted(subjects)

        # Header
        header = ['Seat_No', 'Student_Name', 'Mother_Name']
        for subj in sorted_subjects:
            header.extend([f'Sub_{subj}_Int', f'Sub_{subj}_Ext', f'Sub_{subj}_Tot', f'Sub_{subj}_Grade'])
        header.extend(['Total_Marks', 'Percentage', 'SGPA', 'CGPA', 'Final_Result'])

        writer.writerow(header)

        for student in students:
            row = [
                student.get('seat_no', ''),
                student.get('student_name', ''),
                student.get('mother_name', '')
            ]
            
            # Marks for each subject
            marks_dict = {mark['subject']: mark for mark in student.get('marks', [])}
            for subj in sorted_subjects:
                if subj in marks_dict:
                    mark = marks_dict[subj]
                    row.extend([
                        mark['internal'],
                        mark['external'],
                        mark['total'],
                        mark['grade']
                    ])
                else:
                    row.extend(['', '', '', ''])
            
            # SGPA: use sem4 or cgpa if not
            sgpa = student.get('sgpa', {}).get('sem4', student.get('cgpa', ''))
            
            row.extend([
                student.get('total_marks', 0),
                round(student.get('percentage', 0), 2),
                sgpa,
                student.get('cgpa', ''),
                student.get('final_result', '')
            ])
            
            writer.writerow(row)

        output.seek(0)

        # Clean up temp file
        os.remove(temp_path)

        # Return CSV
        return send_file(io.BytesIO(output.getvalue().encode()), as_attachment=True, download_name='extracted_data.csv', mimetype='text/csv')
    except Exception as e:
        os.remove(temp_path)
        return f'Error processing file: {str(e)}', 500

if __name__ == '__main__':
    app.run(debug=True)