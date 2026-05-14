import { Component } from '@angular/core';
import { HttpClient, HttpClientModule } from '@angular/common/http';
import { CommonModule } from '@angular/common';
import { finalize, timeout, catchError } from 'rxjs/operators';
import { throwError } from 'rxjs';

@Component({
    selector: 'app-upload',
    standalone: true,
    imports: [CommonModule, HttpClientModule],
    templateUrl: './upload.component.html',
    styleUrls: ['./upload.component.css']
})
export class UploadComponent {
    loading = false;
    downloadUrl: string | null = null;
    errorMessage: string | null = null;

    constructor(private http: HttpClient) { }

    onFileSelected(event: any) {
        const file = event.target.files[0];
        if (file) this.uploadFile(file);
    }

    onDrop(event: DragEvent) {
        event.preventDefault();
        const file = event.dataTransfer?.files[0];
        if (file) this.uploadFile(file);
    }

    onDragOver(event: DragEvent) {
        event.preventDefault();
    }

    uploadFile(file: File) {
        console.log('Starting upload...');
        this.loading = true;
        this.downloadUrl = null;
        this.errorMessage = null;

        // Fallback timeout to ensure loading gets cleared
        const fallbackTimeout = setTimeout(() => {
            console.log('Fallback timeout triggered');
            if (this.loading) {
                this.loading = false;
                this.errorMessage = 'פג תוקף הבקשה. אנא נסה שנית.';
            }
        }, 5000);

        const formData = new FormData();
        formData.append('file', file);

        this.http.post<any>('http://localhost:8000/upload', formData)
            .pipe(
                timeout(4000), // 4 second timeout
                catchError(err => {
                    console.error('Caught error in catchError:', err);
                    return throwError(() => err);
                }),
                finalize(() => {
                    console.log('Finalize called, setting loading to false');
                    clearTimeout(fallbackTimeout);
                    this.loading = false;
                })
            )
            .subscribe({
                next: (res) => {
                    console.log('Upload success:', res);
                    this.downloadUrl = res.download_url;
                },
                error: (err) => {
                    console.error('Upload error in subscribe:', err);
                    console.log('Error status:', err.status);
                    console.log('Error name:', err.name);

                    let message = 'שגיאה בהעלאת הקובץ. אנא נסה שנית.';

                    if (err.name === 'TimeoutError') {
                        message = 'פג תוקף הבקשה. אנא נסה שנית.';
                    } else if (err.status === 404) {
                        message = 'השרת לא נמצא (404). אנא בדוק את כתובת השרת.';
                    } else if (err.status === 0) {
                        message = 'לא ניתן להתחבר לשרת. אנא בדוק את חיבור האינטרנט.';
                    } else if (err.error?.message) {
                        message = err.error.message;
                    } else if (err.message) {
                        message = err.message;
                    }

                    this.errorMessage = message;
                    console.log('Error message set to:', this.errorMessage);
                    console.log('Loading should be false now');

                    if (this.loading) {
                        this.loading = false;
                        this.errorMessage = 'פג תוקף הבקשה. אנא נסה שנית.';
                    }
                }
            });
    }
}
