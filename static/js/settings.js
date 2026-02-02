// 系统设置页面JavaScript代码

// 页面加载完成后初始化
window.addEventListener('DOMContentLoaded', function() {
    // 初始化主题
    initTheme();
    
    // 初始化数据库设置表单
    initDbSettingsForm();
    
    // 初始化测试连接按钮
    initTestConnectionButton();
});

// 初始化主题
function initTheme() {
    // 从localStorage获取保存的主题
    const savedTheme = localStorage.getItem('theme') || 'light';
    
    // 应用主题（确保与页面加载时的主题一致）
    applyTheme(savedTheme);
    
    // 设置主题选择器的值（如果存在）
    const themeRadio = document.querySelector(`input[name="theme"][value="${savedTheme}"]`);
    if (themeRadio) {
        themeRadio.checked = true;
        
        // 监听主题选择器的变化
        document.querySelectorAll('input[name="theme"]').forEach(radio => {
            radio.addEventListener('change', function() {
                const selectedTheme = this.value;
                applyTheme(selectedTheme);
                localStorage.setItem('theme', selectedTheme);
                // 更新根元素的主题类
                document.documentElement.classList.remove('theme-light', 'theme-dark');
                document.documentElement.classList.add(`theme-${selectedTheme}`);
            });
        });
    }
}

// 应用主题
function applyTheme(theme) {
    // 移除所有主题类
    document.body.classList.remove('theme-light', 'theme-dark');
    document.documentElement.classList.remove('theme-light', 'theme-dark');
    
    // 添加选中的主题类
    document.body.classList.add(`theme-${theme}`);
    document.documentElement.classList.add(`theme-${theme}`);
    
    // 移除内联样式，让CSS类生效
    document.body.style.backgroundColor = '';
    document.body.style.color = '';
    
    // 移除卡片的内联样式
    document.querySelectorAll('.card, .feature-card, .file-item').forEach(element => {
        element.style.backgroundColor = '';
        element.style.color = '';
        element.style.borderColor = '';
    });
    
    // 移除按钮的内联样式
    document.querySelectorAll('.btn').forEach(button => {
        if (!button.classList.contains('btn-primary') && !button.classList.contains('btn-success') && !button.classList.contains('btn-danger')) {
            button.style.backgroundColor = '';
            button.style.color = '';
        }
    });
}

// 初始化数据库设置表单
function initDbSettingsForm() {
    const form = document.getElementById('db-settings-form');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        // 收集表单数据
        const formData = new FormData(form);
        const data = {
            db_host: formData.get('db_host'),
            db_port: formData.get('db_port'),
            db_user: formData.get('db_user'),
            db_password: formData.get('db_password'),
            db_name: formData.get('db_name')
        };
        
        // 发送保存请求
        fetch('/save-settings', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: new URLSearchParams(data)
        })
        .then(response => response.json())
        .then(result => {
            // 显示结果
            alert(result.message);
            if (result.status === 'success') {
                // 可以添加额外的成功处理逻辑
            }
        })
        .catch(error => {
            console.error('保存设置失败:', error);
            alert('保存设置失败，请检查网络连接');
        });
    });
}

// 初始化测试连接按钮
function initTestConnectionButton() {
    const button = document.getElementById('test-connection-btn');
    if (!button) return;
    
    button.addEventListener('click', function() {
        const form = document.getElementById('db-settings-form');
        if (!form) return;
        
        // 收集表单数据
        const formData = new FormData(form);
        const data = {
            db_host: formData.get('db_host'),
            db_port: formData.get('db_port'),
            db_user: formData.get('db_user'),
            db_password: formData.get('db_password'),
            db_name: formData.get('db_name')
        };
        
        // 禁用按钮并显示加载状态
        button.disabled = true;
        button.innerHTML = '<span class="loading-spinner"></span> 测试中...';
        
        // 发送测试请求
        fetch('/test-connection', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: new URLSearchParams(data)
        })
        .then(response => response.json())
        .then(result => {
            // 恢复按钮状态
            button.disabled = false;
            button.textContent = '测试连接';
            
            // 显示测试结果
            showConnectionResult(result);
        })
        .catch(error => {
            // 恢复按钮状态
            button.disabled = false;
            button.textContent = '测试连接';
            
            console.error('测试连接失败:', error);
            showConnectionResult({ status: 'error', message: '测试连接失败，请检查网络连接' });
        });
    });
}

// 显示连接测试结果
function showConnectionResult(result) {
    const modal = document.getElementById('connection-modal');
    const resultDiv = document.getElementById('connection-result');
    
    if (!modal || !resultDiv) return;
    
    // 设置结果内容
    if (result.status === 'success') {
        resultDiv.innerHTML = `
            <div style="text-align: center; padding: 20px;">
                <div style="font-size: 3rem; margin-bottom: 20px;">✅</div>
                <h4>连接成功！</h4>
                <p style="color: #10b981;">${result.message}</p>
            </div>
        `;
    } else {
        resultDiv.innerHTML = `
            <div style="text-align: center; padding: 20px;">
                <div style="font-size: 3rem; margin-bottom: 20px;">❌</div>
                <h4>连接失败</h4>
                <p style="color: #ef4444;">${result.message}</p>
            </div>
        `;
    }
    
    // 显示模态框
    modal.style.display = 'flex';
    
    // 初始化关闭按钮
    const closeBtn = document.getElementById('close-modal');
    if (closeBtn) {
        closeBtn.addEventListener('click', function() {
            modal.style.display = 'none';
        });
    }
    
    // 点击模态框外部关闭
    window.addEventListener('click', function(e) {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
}

// 帮助文档导航高亮
function initHelpNav() {
    const sections = document.querySelectorAll('.help-section');
    const navLinks = document.querySelectorAll('.help-nav a');
    
    window.addEventListener('scroll', function() {
        let current = '';
        
        sections.forEach(section => {
            const sectionTop = section.offsetTop;
            const sectionHeight = section.clientHeight;
            if (pageYOffset >= (sectionTop - 200)) {
                current = section.getAttribute('id');
            }
        });
        
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href').substring(1) === current) {
                link.classList.add('active');
            }
        });
    });
}

// 初始化帮助文档页面
if (document.querySelector('.help-container')) {
    initHelpNav();
}
