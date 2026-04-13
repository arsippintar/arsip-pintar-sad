pipeline {
    agent any

    environment {
        PATH = "/usr/local/bin:/usr/bin:/bin:${env.PATH}"
    }

    stages {
        stage('Checkout Repo') {
            steps {
                // Pastikan credentialsId sesuai dengan ID yang Anda buat di Jenkins
                git credentialsId: 'github-token-arsip', 
                    url: 'https://github.com/sad202622/arsip-sad-app.git',
                    branch: env.BRANCH_NAME ?: 'main'
            }
        }

        stage('Check Backend (FastAPI)') {
            steps {
                dir('backend') {
                    sh '''
                    echo "Instalasi dependensi Backend..."
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install -r requirements.txt
                    
                    echo "Pengecekan sintaks Python..."
                    # Ini akan mengecek sintaks file main.py tanpa menjalankannya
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
                    # Perintah ini sangat ampuh untuk mendeteksi error sintaks di Vue/Vite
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
