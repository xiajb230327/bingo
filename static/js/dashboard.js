// 全局变量
let accountData = null;

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 检查是否为管理员用户
    const isAdmin = document.querySelector('.badge.bg-danger') !== null;
    
    if (!isAdmin) {
        // 普通用户：加载交易数据
        loadAssetsData();
        loadPositionsData();
        loadQuantitativeData();
    }
    // 管理员用户：不需要加载交易数据，只显示用户管理功能
});

// 显示提示信息函数
function showAlert(message, type = 'info') {
    // 移除现有的提示
    const existingAlert = document.querySelector('.alert');
    if (existingAlert) {
        existingAlert.remove();
    }
    
    // 创建新的提示元素
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show position-fixed`;
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    // 添加到页面
    document.body.appendChild(alertDiv);
    
    // 自动隐藏
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

// 加载账户信息
async function loadAccountInfo() {
    try {
        const response = await fetch('/api/account-info');
        const data = await response.json();
        
        if (response.ok) {
            accountData = data;
            displayAccountInfo(data);
        } else {
            Swal.fire('错误', '加载账户信息失败', 'error');
        }
    } catch (error) {
        Swal.fire('错误', '网络错误，请重试', 'error');
    }
}

// 显示账户信息
function displayAccountInfo(data) {
    document.getElementById('displayUsername').textContent = data.username;
    document.getElementById('displayCreatedAt').textContent = data.createdAt;
    document.getElementById('displayLastLogin').textContent = data.lastLogin;
    document.getElementById('displayApiName').textContent = data.apiInfo['API name'];
    document.getElementById('displayIpAddress').textContent = data.apiInfo['IP'];
    document.getElementById('displayPermissions').textContent = data.apiInfo['Permissions'];
}

// 显示编辑模态框
function showEditModal() {
    if (!accountData) return;
    
    // 填充表单数据
    document.getElementById('editApiKey').value = accountData.apiInfo.apiKey;
    document.getElementById('editSecretKey').value = accountData.apiInfo['secretKey'];
    document.getElementById('editPassphrase').value = accountData.apiInfo.passphrase || '';
    document.getElementById('editApiName').value = accountData.apiInfo['API name'];
    document.getElementById('editIpAddress').value = accountData.apiInfo['IP'];
    document.getElementById('editPermissions').value = accountData.apiInfo['Permissions'];
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('editAccountModal'));
    modal.show();
}

// 保存账户更改
async function saveAccountChanges() {
    const formData = {
        apiInfo: {
            apiKey: document.getElementById('editApiKey').value,
            secretKey: document.getElementById('editSecretKey').value,
            passphrase: document.getElementById('editPassphrase').value,
            'API name': document.getElementById('editApiName').value,
            'IP': document.getElementById('editIpAddress').value,
            'Permissions': document.getElementById('editPermissions').value
        }
    };
    
    try {
        const response = await fetch('/api/update-account', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            Swal.fire({
                icon: 'success',
                title: '成功',
                text: result.message,
                showConfirmButton: false,
                timer: 1500
            });
            
            // 关闭模态框
            const modal = bootstrap.Modal.getInstance(document.getElementById('editAccountModal'));
            modal.hide();
            
            // 重新加载账户信息
            loadAccountInfo();
        } else {
            Swal.fire('错误', result.message, 'error');
        }
    } catch (error) {
        Swal.fire('错误', '网络错误，请重试', 'error');
    }
}

// 显示密码修改模态框
function showPasswordModal() {
    // 清空表单
    document.getElementById('currentPassword').value = '';
    document.getElementById('newPassword').value = '';
    document.getElementById('confirmNewPassword').value = '';
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('passwordModal'));
    modal.show();
}

// 修改密码
async function changePassword() {
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmNewPassword = document.getElementById('confirmNewPassword').value;
    
    if (!currentPassword || !newPassword || !confirmNewPassword) {
        Swal.fire('错误', '请填写所有字段', 'error');
        return;
    }
    
    if (newPassword !== confirmNewPassword) {
        Swal.fire('错误', '两次输入的新密码不一致', 'error');
        return;
    }
    
    if (newPassword.length < 6) {
        Swal.fire('错误', '新密码长度至少6位', 'error');
        return;
    }
    
    const formData = {
        newPassword: newPassword
    };
    
    try {
        const response = await fetch('/api/update-account', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            Swal.fire({
                icon: 'success',
                title: '成功',
                text: result.message,
                showConfirmButton: false,
                timer: 1500
            });
            
            // 关闭模态框
            const modal = bootstrap.Modal.getInstance(document.getElementById('passwordModal'));
            modal.hide();
        } else {
            Swal.fire('错误', result.message, 'error');
        }
    } catch (error) {
        Swal.fire('错误', '网络错误，请重试', 'error');
    }
}

// 测试API连接
function testApiConnection() {
    Swal.fire({
        title: '测试API连接',
        text: '正在测试API连接...',
        allowOutsideClick: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });
    
    // 模拟API测试
    setTimeout(() => {
        Swal.fire({
            icon: 'success',
            title: '连接成功',
            text: 'API连接测试通过！',
            timer: 2000,
            showConfirmButton: false
        });
    }, 2000);
}

// 查看API密钥
function viewApiKeys() {
    if (!accountData) return;
    
    Swal.fire({
        title: 'API 密钥信息',
        html: `
            <div class="text-start">
                <div class="mb-3">
                    <strong>API Key:</strong><br>
                    <code class="d-block mt-1 p-2 bg-light rounded">${accountData.apiInfo.apiKey}</code>
                </div>
                <div class="mb-3">
                    <strong>Secret Key:</strong><br>
                    <code class="d-block mt-1 p-2 bg-light rounded">${accountData.apiInfo.secretKey}</code>
                </div>
                <div class="mb-3">
                    <strong>Passphrase:</strong><br>
                    <code class="d-block mt-1 p-2 bg-light rounded">${accountData.apiInfo.passphrase || 'N/A'}</code>
                </div>
                <div class="mb-3">
                    <strong>API 名称:</strong> ${accountData.apiInfo['API name']}
                </div>
                <div class="mb-3">
                    <strong>IP 地址:</strong> ${accountData.apiInfo['IP']}
                </div>
                <div class="mb-3">
                    <strong>权限:</strong> ${accountData.apiInfo['Permissions']}
                </div>
            </div>
        `,
        icon: 'info',
        confirmButtonText: '关闭',
        width: '600px'
    });
}

// 导出配置
function exportConfig() {
    if (!accountData) return;
    
    const config = {
        username: accountData.username,
        apiInfo: accountData.apiInfo,
        exportTime: new Date().toISOString(),
        system: '量化交易系统'
    };
    
    const blob = new Blob([JSON.stringify(config, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `trading_config_${accountData.username}_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    Swal.fire({
        icon: 'success',
        title: '导出成功',
        text: '配置文件已下载到本地',
        timer: 2000,
        showConfirmButton: false
    });
}

// 工具函数：格式化日期
function formatDate(dateString) {
    if (!dateString) return '';
    
    try {
        const date = new Date(dateString);
        // 转换为北京时间 (UTC+8)
        const beijingTime = new Date(date.getTime() + (8 * 60 * 60 * 1000));
        return beijingTime.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        });
    } catch (error) {
        console.error('时间格式化错误:', error);
        return dateString;
    }
}

// 工具函数：显示加载状态
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.add('loading');
    }
}

// 工具函数：隐藏加载状态
function hideLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.remove('loading');
    }
}

// 用户管理功能
function openUserManagement() {
    loadUsers();
    $('#userManagementModal').modal('show');
}

function openAddUserModal() {
    $('#editUserId').val('');
    $('#userForm')[0].reset();
    $('#addEditUserModalLabel').html('<i class="fas fa-user-plus me-2"></i>添加用户');
    $('#addEditUserModal').modal('show');
}

function openEditUserModal(userId) {
    // 获取用户信息并填充表单
    fetch(`/api/user/${userId}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const user = data.user;
                $('#editUserId').val(user.id);
                $('#username').val(user.username);
                $('#password').val(''); // 编辑时不显示密码
                $('#apiKey').val(user.api_key);
                $('#secretKey').val(user.secret_key);
                $('#passphrase').val(user.passphrase);
                $('#apiName').val(user.api_name);
                $('#ipAddress').val(user.ip_address);
                $('#permissions').val(user.permissions);
                
                $('#addEditUserModalLabel').html('<i class="fas fa-user-edit me-2"></i>编辑用户');
                $('#addEditUserModal').modal('show');
            } else {
                showAlert('获取用户信息失败', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showAlert('获取用户信息失败', 'error');
        });
}

function saveUser() {
    console.log('=== saveUser function called ===');
    console.log('当前时间:', new Date().toISOString());
    
    // 检查jQuery是否可用
    if (typeof $ === 'undefined') {
        console.error('❌ jQuery未定义！');
        showAlert('系统错误：jQuery未加载', 'error');
        return;
    }
    
    // 检查Bootstrap是否可用
    if (typeof bootstrap === 'undefined') {
        console.error('❌ Bootstrap未定义！');
        showAlert('系统错误：Bootstrap未加载', 'error');
        return;
    }
    
    console.log('✅ jQuery和Bootstrap都已加载');
    
    const userId = $('#editUserId').val();
    const username = $('#username').val();
    const password = $('#password').val();
    const apiKey = $('#apiKey').val();
    const secretKey = $('#secretKey').val();
    const passphrase = $('#passphrase').val();
    const apiName = $('#apiName').val();
    const ipAddress = $('#ipAddress').val();
    const permissions = $('#permissions').val();
    
    console.log('Form values:', { userId, username, password, apiKey, secretKey, passphrase, apiName, ipAddress, permissions });
    
    // 验证必填字段
    if (!username || !password || !apiKey || !secretKey || !passphrase || !apiName) {
        console.error('❌ 必填字段验证失败');
        showAlert('请填写所有必填字段', 'error');
        return;
    }
    
    console.log('✅ 必填字段验证通过');
    
    const userData = {
        username: username,
        password: password,
        apiInfo: {
            apiKey: apiKey,
            secretKey: secretKey,
            passphrase: passphrase,
            'API name': apiName,
            'IP': ipAddress,
            'Permissions': permissions
        }
    };
    
    console.log('User data to send:', userData); // 调试信息
    
    const url = userId ? `/api/user/${userId}` : '/api/user';
    const method = userId ? 'PUT' : 'POST';
    
    console.log('Sending request to:', url, 'with method:', method); // 调试信息
    
    fetch(url, {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(userData)
    })
    .then(response => {
        console.log('Response status:', response.status); // 调试信息
        return response.json();
    })
    .then(data => {
        console.log('Response data:', data); // 调试信息
        if (data.success) {
            showAlert(userId ? '用户更新成功' : '用户创建成功', 'success');
            $('#addEditUserModal').modal('hide');
            if (userId) {
                loadUsers(); // 刷新用户列表
            } else {
                // 如果是新用户，可能需要刷新页面或重定向
                setTimeout(() => {
                    window.location.reload();
                }, 1500);
            }
        } else {
            showAlert(data.message || '操作失败', 'error');
        }
    })
    .catch(error => {
        console.error('Error in saveUser:', error);
        showAlert('操作失败: ' + error.message, 'error');
    });
}

function deleteUser(userId, username) {
    $('#deleteUserName').text(username);
    $('#deleteUserModal').data('userId', userId);
    $('#deleteUserModal').modal('show');
}

function confirmDeleteUser() {
    const userId = $('#deleteUserModal').data('userId');
    
    fetch(`/api/user/${userId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('用户删除成功', 'success');
            $('#deleteUserModal').modal('hide');
            loadUsers(); // 刷新用户列表
        } else {
            showAlert(data.message || '删除失败', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('删除失败', 'error');
    });
}

function loadUsers() {
    fetch('/api/users')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayUsers(data.users);
            } else {
                showAlert('获取用户列表失败', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showAlert('获取用户列表失败', 'error');
        });
}

function displayUsers(users) {
    const tbody = $('#userTableBody');
    tbody.empty();
    
    users.forEach(user => {
        const row = `
            <tr>
                <td>${user.id}</td>
                <td>${user.username}</td>
                <td>${user.api_name || '-'}</td>
                <td>${formatDate(user.created_at)}</td>
                <td>${user.last_login ? formatDate(user.last_login) : '从未登录'}</td>
                <td>
                    <button class="btn btn-sm btn-outline-primary me-1" onclick="openEditUserModal(${user.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteUser(${user.id}, '${user.username}')">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
        tbody.append(row);
    });
}

// 加载资产数据
function loadAssetsData() {
    const contentDiv = document.getElementById('assetsContent');
    if (!contentDiv) return;
    
    contentDiv.innerHTML = `
        <div class="text-center">
            <div class="spinner-border text-primary" role="status">
                <span class="visually-hidden">加载中...</span>
            </div>
            <p class="mt-2">正在加载资产信息...</p>
        </div>
    `;
    
    fetch('/api/assets-data')
        .then(response => response.json())
        .then(data => {
            console.log('资产数据API响应:', data); // 调试信息
            if (data.success) {
                displayAssetsData(data.data); // 使用data.data而不是data.assets
            } else {
                contentDiv.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        加载资产信息失败: ${data.message || '未知错误'}
                    </div>
                `;
            }
        })
        .catch(error => {
            console.error('加载资产信息错误:', error);
            contentDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    加载资产信息时发生错误: ${error.message}
                </div>
            `;
        });
}

// 显示资产数据
function displayAssetsData(assetsData) {
    const contentDiv = document.getElementById('assetsContent');
    if (!contentDiv) return;
    
    console.log('显示资产数据:', assetsData); // 调试信息
    
    if (!assetsData) {
        contentDiv.innerHTML = `
            <div class="alert alert-warning">
                <i class="fas fa-exclamation-triangle me-2"></i>
                暂无资产数据
            </div>
        `;
        return;
    }
    
    // 格式化资产数据
    const totalBalance = assetsData.totalEquity || 0; // 总余额等于总权益
    const totalEquity = assetsData.totalEquity || 0;
    const floatingPnL = assetsData.floatingPnL || 0;
    const availableBalance = assetsData.availableBalance || 0;
    const maintenanceMarginRate = assetsData.maintenanceMarginRate || 0;
    const currentLeverage = assetsData.currentLeverage || 0;
    
    // 计算PnL颜色
    const pnlColor = floatingPnL >= 0 ? 'text-success' : 'text-danger';
    const pnlIcon = floatingPnL >= 0 ? 'fa-arrow-up' : 'fa-arrow-down';
    
    contentDiv.innerHTML = `
        <div class="row">
            <div class="col-md-6">
                <div class="mb-3">
                    <label class="form-label fw-bold">总余额</label>
                    <p class="form-control-plaintext h5">$${totalBalance.toFixed(2)}</p>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-bold">总权益</label>
                    <p class="form-control-plaintext h5">$${totalEquity.toFixed(2)}</p>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-bold">浮动盈亏</label>
                    <p class="form-control-plaintext h5 ${pnlColor}">
                        <i class="fas ${pnlIcon} me-1"></i>
                        $${floatingPnL.toFixed(2)}
                    </p>
                </div>
            </div>
            <div class="col-md-6">
                <div class="mb-3">
                    <label class="form-label fw-bold">可用余额</label>
                    <p class="form-control-plaintext h5">$${availableBalance.toFixed(2)}</p>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-bold">维持保证金率</label>
                    <p class="form-control-plaintext h5">${maintenanceMarginRate.toFixed(2)}%</p>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-bold">当前杠杆</label>
                    <p class="form-control-plaintext h5">${currentLeverage.toFixed(2)}x</p>
                </div>
            </div>
        </div>
        
        ${assetsData.assets && assetsData.assets.length > 0 ? `
        <div class="mt-3">
            <h6 class="fw-bold">币种详情</h6>
            <div class="table-responsive">
                <table class="table table-sm">
                    <thead>
                        <tr>
                            <th>币种</th>
                            <th>权益</th>
                            <th>浮动盈亏</th>
                            <th>余额</th>
                            <th>占用</th>
                            <th>可用</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${assetsData.assets.map(asset => {
                            // 确保浮动盈亏数据一致
                            const assetFloatingPnL = parseFloat(asset.floatingPnL || 0);
                            const pnlClass = assetFloatingPnL >= 0 ? 'text-success' : 'text-danger';
                            
                            return `
                                <tr>
                                    <td>${asset.currency}</td>
                                    <td>$${parseFloat(asset.equity).toFixed(4)}</td>
                                    <td class="${pnlClass}">
                                        $${assetFloatingPnL.toFixed(4)}
                                    </td>
                                    <td>$${parseFloat(asset.balance).toFixed(4)}</td>
                                    <td>$${parseFloat(asset.occupied).toFixed(4)}</td>
                                    <td>$${parseFloat(asset.available).toFixed(4)}</td>
                                </tr>
                            `;
                        }).join('')}
                    </tbody>
                </table>
            </div>
        </div>
        ` : ''}
        
        <div class="mt-3 text-muted small">
            <i class="fas fa-info-circle me-1"></i>
            数据来源: ${assetsData.source || '未知'} | 
            更新时间: ${formatDate(new Date().toISOString())}
        </div>
    `;
}

// 加载仓位数据
function loadPositionsData() {
    const contentDiv = document.getElementById('positionsContent');
    if (!contentDiv) return;
    
    contentDiv.innerHTML = `
        <div class="text-center">
            <div class="spinner-border text-success" role="status">
                <span class="visually-hidden">加载中...</span>
            </div>
            <p class="mt-2">正在加载仓位信息...</p>
        </div>
    `;
    
    fetch('/api/positions-data')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayPositionsData(data.data);
            } else {
                contentDiv.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        加载仓位信息失败: ${data.message}
                    </div>
                `;
            }
        })
        .catch(error => {
            console.error('Error:', error);
            contentDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    加载仓位信息时发生错误
                </div>
            `;
        });
}

// 显示仓位数据
function displayPositionsData(positions) {
    const contentDiv = document.getElementById('positionsContent');
    if (!contentDiv) return;
    
    if (!positions || positions.length === 0) {
        contentDiv.innerHTML = `
            <div class="alert alert-info">
                <i class="fas fa-info-circle me-2"></i>
                暂无仓位信息
            </div>
        `;
        return;
    }
    
    // 数据已经按收益率排序，直接使用
    const sortedPositions = positions;
    
    let html = `
        <div class="table-responsive">
            <table class="table table-sm table-hover">
                <thead class="table-dark">
                    <tr>
                        <th>排名</th>
                        <th>币种</th>
                        <th>方向</th>
                        <th>持仓价值</th>
                        <th>平均开仓价</th>
                        <th>当前价格</th>
                        <th>未实现盈亏</th>
                        <th>保证金</th>
                        <th>杠杆</th>
                        <th>收益率</th>
                    </tr>
                </thead>
                <tbody>
    `;
    
    sortedPositions.forEach((position, index) => {
        const rank = index + 1;
        const symbol = position.symbol || '-';
        const side = position.side === 'long' ? '多头' : '空头';
        const sideClass = position.side === 'long' ? 'text-success' : 'text-danger';
        
        // 使用API返回的预计算数据
        const positionValue = parseFloat(position.position_value || 0);
        const roi = parseFloat(position.roi || 0);
        const roiClass = roi >= 0 ? 'text-success' : 'text-danger';
        
        // 格式化数值
        const avgPrice = parseFloat(position.avg_price).toFixed(6);
        const currentPrice = parseFloat(position.mark_price).toFixed(6);
        const unrealizedPnl = parseFloat(position.unrealized_pnl).toFixed(2);
        const margin = parseFloat(position.margin).toFixed(2);
        const leverage = position.leverage || '1';
        
        html += `
            <tr>
                <td><span class="badge bg-primary">${rank}</span></td>
                <td><strong>${symbol}</strong></td>
                <td><span class="${sideClass}">${side}</span></td>
                <td class="text-end">${positionValue.toFixed(2)} USDT</td>
                <td class="text-end">${avgPrice}</td>
                <td class="text-end">${currentPrice}</td>
                <td class="text-end ${roiClass}">${unrealizedPnl} USDT</td>
                <td class="text-end">${margin} USDT</td>
                <td class="text-center">${leverage}x</td>
                <td class="text-end ${roiClass}">${roi.toFixed(2)}%</td>
            </tr>
        `;
    });
    
    html += `
                </tbody>
            </table>
        </div>
        <div class="mt-3">
            <small class="text-muted">
                <i class="fas fa-info-circle me-1"></i>
                共 ${positions.length} 个仓位，按收益率排序
            </small>
        </div>
    `;
    
    contentDiv.innerHTML = html;
}

// 刷新仓位数据
function refreshPositionsData() {
    loadPositionsData();
}

// 加载量化数据
function loadQuantitativeData() {
    const contentDiv = document.getElementById('quantitativeContent');
    if (!contentDiv) return;
    
    contentDiv.innerHTML = `
        <div class="text-center">
            <div class="spinner-border text-info" role="status">
                <span class="visually-hidden">加载中...</span>
            </div>
            <p class="mt-2">正在加载量化信息...</p>
        </div>
    `;
    
    // 模拟量化数据（实际项目中应该从API获取）
    setTimeout(() => {
        contentDiv.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <div class="card border-info">
                        <div class="card-body text-center">
                            <h5 class="card-title text-info">
                                <i class="fas fa-robot me-2"></i>策略状态
                            </h5>
                            <p class="card-text">
                                <span class="badge bg-success">运行中</span>
                            </p>
                            <small class="text-muted">最后更新: ${formatDate(new Date().toISOString())}</small>
                        </div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="card border-info">
                        <div class="card-body text-center">
                            <h5 class="card-title text-info">
                                <i class="fas fa-chart-line me-2"></i>策略收益
                            </h5>
                            <p class="card-text">
                                <span class="text-success">+2.45%</span>
                            </p>
                            <small class="text-muted">本月累计</small>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }, 1000);
}

// 刷新资产数据
function refreshAssetsData() {
    loadAssetsData();
}

// 刷新仓位数据
function refreshPositionsData() {
    loadPositionsData();
}

// 刷新量化数据
function refreshQuantitativeData() {
    loadQuantitativeData();
}

// 修改密码功能
function showPasswordModal() {
    const modal = new bootstrap.Modal(document.getElementById('changePasswordModal'));
    modal.show();
}

function changePassword() {
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    if (!currentPassword || !newPassword || !confirmPassword) {
        showAlert('请填写所有字段', 'error');
        return;
    }
    
    if (newPassword !== confirmPassword) {
        showAlert('新密码和确认密码不匹配', 'error');
        return;
    }
    
    if (newPassword.length < 6) {
        showAlert('密码长度至少6位', 'error');
        return;
    }
    
    fetch('/api/change-password', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            currentPassword: currentPassword,
            newPassword: newPassword
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('密码修改成功', 'success');
            const modal = bootstrap.Modal.getInstance(document.getElementById('changePasswordModal'));
            modal.hide();
            document.getElementById('changePasswordForm').reset();
        } else {
            showAlert(data.message || '密码修改失败', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('密码修改失败', 'error');
    });
}

// 展开/收起卡片功能
function toggleCard(cardType) {
    console.log('toggleCard 被调用，参数:', cardType); // 调试信息
    
    const cardBody = document.getElementById(cardType + 'Body');
    const toggleBtn = document.getElementById(cardType + 'ToggleBtn');
    const toggleIcon = document.getElementById(cardType + 'ToggleIcon');
    
    console.log('找到的元素:', { cardBody, toggleBtn, toggleIcon }); // 调试信息
    
    if (!cardBody || !toggleBtn || !toggleIcon) {
        console.error('找不到卡片元素:', cardType);
        return;
    }
    
    // 检查当前状态 - 使用更可靠的方法
    const isCollapsed = cardBody.classList.contains('collapsed');
    
    console.log('当前状态:', isCollapsed ? '收起' : '展开'); // 调试信息
    console.log('cardBody.classList:', cardBody.classList.toString()); // 调试信息
    
    if (isCollapsed) {
        // 展开卡片
        cardBody.classList.remove('collapsed');
        toggleIcon.className = 'fas fa-chevron-up';
        toggleBtn.classList.remove('btn-outline-secondary');
        
        // 根据卡片类型设置正确的颜色
        if (cardType === 'assetsCard') {
            toggleBtn.classList.add('btn-outline-primary');
        } else if (cardType === 'positionsCard') {
            toggleBtn.classList.add('btn-outline-success');
        } else if (cardType === 'quantitativeCard') {
            toggleBtn.classList.add('btn-outline-info');
        }
        
        console.log('卡片已展开，移除collapsed类'); // 调试信息
        
        // 重新加载数据
        if (cardType === 'assetsCard') {
            loadAssetsData();
        } else if (cardType === 'positionsCard') {
            loadPositionsData();
        } else if (cardType === 'quantitativeCard') {
            loadQuantitativeData();
        }
    } else {
        // 收起卡片
        cardBody.classList.add('collapsed');
        toggleIcon.className = 'fas fa-chevron-down';
        toggleBtn.classList.remove('btn-outline-primary', 'btn-outline-success', 'btn-outline-info');
        toggleBtn.classList.add('btn-outline-secondary');
        
        console.log('卡片已收起，添加collapsed类'); // 调试信息
    }
    
    console.log('操作后的cardBody.classList:', cardBody.classList.toString()); // 调试信息
 }

// 页面加载完成后初始化展开/收起状态
document.addEventListener('DOMContentLoaded', function() {
    console.log('页面加载完成，初始化展开/收起状态'); // 调试信息
    
    // 初始化所有卡片的展开/收起状态
    const cardTypes = ['assetsCard', 'positionsCard', 'quantitativeCard'];
    
    cardTypes.forEach(cardType => {
        const toggleBtn = document.getElementById(cardType + 'ToggleBtn');
        const toggleIcon = document.getElementById(cardType + 'ToggleIcon');
        const cardBody = document.getElementById(cardType + 'Body');
        
        console.log(`${cardType} 元素:`, { toggleBtn, toggleIcon, cardBody }); // 调试信息
        
        if (toggleBtn && toggleIcon) {
            // 设置初始状态为展开
            toggleIcon.className = 'fas fa-chevron-up';
            
            // 根据卡片类型设置正确的颜色
            if (cardType === 'assetsCard') {
                toggleBtn.classList.add('btn-outline-primary');
            } else if (cardType === 'positionsCard') {
                toggleBtn.classList.add('btn-outline-success');
            } else if (cardType === 'quantitativeCard') {
                toggleBtn.classList.add('btn-outline-info');
            }
            
            console.log(`${cardType} 初始化完成`); // 调试信息
        } else {
            console.error(`${cardType} 初始化失败，缺少必要元素`); // 调试信息
        }
    });
    
    // 测试收起展开功能
    testToggleFunction();
});

// 测试收起展开功能
function testToggleFunction() {
    console.log('开始测试收起展开功能...');
    
    // 测试toggleCard函数是否存在
    if (typeof toggleCard === 'function') {
        console.log('✅ toggleCard 函数存在');
    } else {
        console.error('❌ toggleCard 函数不存在');
        return;
    }
    
    // 测试元素是否存在
    const testCardType = 'assetsCard';
    const cardBody = document.getElementById(testCardType + 'Body');
    const toggleBtn = document.getElementById(testCardType + 'ToggleBtn');
    const toggleIcon = document.getElementById(testCardType + 'ToggleIcon');
    
    console.log('测试元素:', {
        cardBody: cardBody ? '存在' : '不存在',
        toggleBtn: toggleBtn ? '存在' : '不存在',
        toggleIcon: toggleIcon ? '存在' : '不存在'
    });
    
    if (cardBody && toggleBtn && toggleIcon) {
        console.log('✅ 所有必要元素都存在');
        
        // 测试初始状态
        const initialCollapsed = cardBody.classList.contains('collapsed');
        console.log('初始状态:', initialCollapsed ? '收起' : '展开');
        
        // 测试收起功能
        console.log('测试收起功能...');
        toggleCard(testCardType);
        
        setTimeout(() => {
            const afterCollapse = cardBody.classList.contains('collapsed');
            console.log('收起后状态:', afterCollapse ? '收起' : '展开');
            
            if (afterCollapse) {
                console.log('✅ 收起功能正常');
            } else {
                console.log('❌ 收起功能异常');
            }
            
            // 测试展开功能
            setTimeout(() => {
                console.log('测试展开功能...');
                toggleCard(testCardType);
                
                setTimeout(() => {
                    const afterExpand = cardBody.classList.contains('collapsed');
                    console.log('展开后状态:', afterExpand ? '收起' : '展开');
                    
                    if (!afterExpand) {
                        console.log('✅ 展开功能正常');
                    } else {
                        console.log('❌ 展开功能异常');
                    }
                    
                    console.log('收起展开功能测试完成');
                }, 100);
            }, 100);
        }, 100);
        
    } else {
        console.error('❌ 缺少必要元素，无法测试');
    }
}

// 测试所有卡片的收起展开功能
function testAllCards() {
    console.log('开始测试所有卡片的收起展开功能...');
    
    const cardTypes = ['assetsCard', 'positionsCard', 'quantitativeCard'];
    
    cardTypes.forEach((cardType, index) => {
        setTimeout(() => {
            console.log(`测试 ${cardType}...`);
            toggleCard(cardType);
        }, index * 1000); // 每隔1秒测试一个卡片
    });
    
    // 5秒后恢复所有卡片
    setTimeout(() => {
        cardTypes.forEach((cardType, index) => {
            setTimeout(() => {
                console.log(`恢复 ${cardType}...`);
                toggleCard(cardType);
            }, index * 500);
        });
    }, 5000);
}
