pipeline {
    agent any

    environment {
        PATH = "/usr/local/bin:/usr/bin:/bin:${env.PATH}"
    }

    stages {
        // TAHAP CHECKOUT DIHAPUS KARENA JENKINS SUDAH MELAKUKANNYA OTOMATIS

        stage('Check Backend (FastAPI)') {
            steps {
                dir('backend') {
                    sh '''
                    echo "Instalasi dependensi Backend..."
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install -r requirements.txt
                    
                    echo "Pengecekan sintaks Python..."
                    python3 -m py_compile main.py
                    echo "Backend Aman!"
                    '''
                }
            }
        }

        stage('Build Frontend (Vue)') {
            steps {
                dir('frontend') {
                    sh '''
                    echo "Instalasi dependensi Frontend..."
                    npm install
                    
                    echo "Proses Build Frontend..."
                    npm run build
                    echo "Frontend Build Aman!"
                    '''
                }
            }
        }
    }
    
    post {
        success {
            echo "✅ Build Sukses! Tidak ada error sintaksis yang terdeteksi."
        }
        failure {
            echo "❌ Build Gagal! Cek log Jenkins untuk melihat letak error sintaksisnya."
        }
    }
}
