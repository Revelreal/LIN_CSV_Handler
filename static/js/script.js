// 数据库连接测试
async function testDatabase() {
    const statusArea = document.getElementById('status-area');
    statusArea.innerHTML = '<p>正在测试数据库连接...</p>';

    try {
        const response = await fetch('/test-db');
        const data = await response.json();

        if (data.status === 'success') {
            statusArea.innerHTML = `
                <div class="status-success">
                    <p>✅ ${data.message}</p>
                </div>
            `;
        } else {
            statusArea.innerHTML = `
                <div class="status-error">
                    <p>❌ ${data.message}</p>
                </div>
            `;
        }
    } catch (error) {
        statusArea.innerHTML = `
            <div class="status-error">
                <p>❌ 网络错误: ${error.message}</p>
            </div>
        `;
    }
}

// 文件上传功能
function setupFileUpload() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const fileList = document.getElementById('fileList');

    if (dropZone) {
        // 点击触发文件选择
        dropZone.addEventListener('click', () => {
            fileInput.click();
        });

        // 拖拽功能
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        });

        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('dragover');
        });

        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            handleFiles(e.dataTransfer.files);
        });

        // 文件选择变化
        fileInput.addEventListener('change', (e) => {
            handleFiles(e.target.files);
        });
    }
}

function handleFiles(files) {
    const fileList = document.getElementById('fileList');
    const uploadBtn = document.getElementById('uploadBtn');

    if (files.length > 0) {
        const file = files[0];
        if (file.name.endsWith('.csv')) {
            fileList.innerHTML = `
                <div class="file-item">
                    <div>
                        <strong>${file.name}</strong>
                        <span>(${(file.size / 1024).toFixed(1)} KB)</span>
                    </div>
                </div>
            `;
            uploadBtn.disabled = false;
        } else {
            alert('请选择CSV文件');
        }
    }
}

async function uploadFile() {
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const progressBar = document.querySelector('.progress');

    if (fileInput.files.length === 0) {
        alert('请先选择文件');
        return;
    }

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    uploadBtn.disabled = true;
    uploadBtn.textContent = '上传中...';
    progressBar.style.width = '30%';

    try {
        const response = await fetch('/upload-csv', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        progressBar.style.width = '100%';

        if (data.status === 'success') {
            alert('文件上传成功!');
            // 可以在这里处理成功后的逻辑
            if (data.file_info) {
                console.log('文件信息:', data.file_info);
            }
        } else {
            alert('上传失败: ' + data.message);
        }
    } catch (error) {
        alert('上传错误: ' + error.message);
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = '开始上传';
        setTimeout(() => {
            progressBar.style.width = '0%';
        }, 1000);
    }
}

// 删除单个文件及其对应的数据
async function deleteFile(fileId) {
    if (!confirm('确定要删除这个文件及其对应的数据吗？此操作不可恢复。')) {
        return;
    }

    try {
        const response = await fetch(`/delete-file/${fileId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (data.status === 'success') {
            alert('文件和数据删除成功！');
            // 刷新页面以更新文件列表
            window.location.reload();
        } else {
            alert('删除失败: ' + data.message);
        }
    } catch (error) {
        alert('删除错误: ' + error.message);
    }
}

// 删除所有LIN数据和文件记录
async function deleteAllData() {
    if (!confirm('确定要删除所有LIN数据和文件记录吗？此操作不可恢复。')) {
        return;
    }

    try {
        const response = await fetch('/delete-all-tables', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (data.status === 'success') {
            alert(`成功删除 ${data.deleted_tables} 个数据表和 ${data.deleted_records} 个文件记录！`);
            // 刷新页面以更新文件列表
            window.location.reload();
        } else {
            alert('删除失败: ' + data.message);
        }
    } catch (error) {
        alert('删除错误: ' + error.message);
    }
}

// 日志管理功能
async function refreshLogs() {
    const logsContainer = document.getElementById('system-logs');
    if (!logsContainer) return; // 如果元素不存在，直接返回
    
    logsContainer.innerHTML = '<p>加载系统日志中...</p>';

    try {
        const response = await fetch('/get-logs');
        const data = await response.json();

        if (data.status === 'success') {
            if (data.logs && data.logs.length > 0) {
                let logsHtml = '<div class="log-items">';
                data.logs.forEach(log => {
                    const logClass = log.level === 'error' ? 'log-error' : log.level === 'warning' ? 'log-warning' : 'log-info';
                    logsHtml += `
                        <div class="log-item ${logClass}">
                            <div class="log-time">${log.timestamp}</div>
                            <div class="log-message">${log.message}</div>
                            ${log.details ? `<div class="log-details">${log.details}</div>` : ''}
                        </div>
                    `;
                });
                logsHtml += '</div>';
                logsContainer.innerHTML = logsHtml;
            } else {
                logsContainer.innerHTML = '<p>暂无系统日志记录</p>';
            }
        } else {
            logsContainer.innerHTML = `<p>加载日志失败: ${data.message}</p>`;
        }
    } catch (error) {
        logsContainer.innerHTML = `<p>网络错误: ${error.message}</p>`;
    }
}

async function clearLogs() {
    if (!confirm('确定要清空所有系统日志吗？此操作不可恢复。')) {
        return;
    }

    try {
        const response = await fetch('/clear-logs', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.status === 'success') {
            alert('日志清空成功！');
            refreshLogs();
        } else {
            alert('清空日志失败: ' + data.message);
        }
    } catch (error) {
        alert('清空日志错误: ' + error.message);
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    setupFileUpload();
    refreshLogs(); // 页面加载时自动加载日志
});