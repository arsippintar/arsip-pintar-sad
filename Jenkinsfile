pipeline {
    agent any

    environment {
        PATH = "/usr/local/bin:/usr/bin:/bin:${env.PATH}"
    }

    stages {
        stage('Backend: Build & Check') {
            steps {
                dir('backend') {
                    sh '''
                    echo "Instalasi dependensi Backend..."
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install -r requirements.txt
                    
                    echo "Pengecekan sintaks Python..."
                    python3 -m py_compile main.py
                    echo "Build Backend Aman!"
                    '''
                }
            }
        }

        stage('Backend: Unit Test') {
            steps {
                dir('backend') {
                    withEnv([
                        'DB_HOST=100.100.30.51', 
                        'DB_PORT=3432', 
                        'DB_NAME=arsip_db_test',
                        'MINIO_URL=100.100.30.51:3000'
                    ]) {
                    sh '''
                    . venv/bin/activate
                    
                    echo "Menjalankan seluruh test di folder backend/tests/..."
                    python3 -m pytest tests/
                    echo "Test Backend Aman!"
                    '''
                }
            }
        }

        stage('Frontend: Build') {
            steps {
                dir('frontend') {
                    sh '''
                    echo "Instalasi dependensi Frontend..."
                    npm install
                    
                    echo "Proses Build Frontend..."
                    npm run build
                    echo "Build Frontend Aman!"
                    '''
                }
            }
        }

        stage('Frontend: Unit Test') {
            steps {
                dir('frontend') {
                    sh '''
                    echo "Menjalankan script "test" yang ada di package.json ..."
                    npm run test             
                    echo "Test Frontend Aman!..."
                    '''
                }
            }
        }
    }
    
    post {
        success {
            echo "✅ SEMPURNA! Build Sukses dan Semua Test (Backend & Frontend) Lolos."
        }
        failure {
            echo "❌ GAGAL! Periksa log Jenkins untuk melihat proses mana yang error."
        }
    }
}
