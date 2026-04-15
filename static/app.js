document.getElementById('uploadForm').addEventListener('submit', function(e) {
    e.preventDefault();
    const formData = new FormData(this);
    const status = document.getElementById('status');
    const button = this.querySelector('button');
    
    // Disable button and show loading
    button.disabled = true;
    button.textContent = 'Processing...';
    status.textContent = 'Extracting data from PDF, please wait...';
    
    fetch('/upload', {
        method: 'POST',
        body: formData
    }).then(response => {
        if (response.ok) {
            return response.blob();
        } else {
            return response.text().then(text => {
                throw new Error(text || 'Error extracting data');
            });
        }
    }).then(blob => {
        // Create download link
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'extracted_data.csv';
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
        
        // Reset form
        status.textContent = 'Download started! Data extracted successfully.';
        button.disabled = false;
        button.textContent = 'Extract and Download Data';
    }).catch(error => {
        status.textContent = 'Error: ' + error.message;
        button.disabled = false;
        button.textContent = 'Extract and Download Data';
    });
});