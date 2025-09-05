/**
 * 网格策略页面JavaScript功能
 */

// 全局变量
let strategiesData = [];
let operationsData = [];
let summaryData = {};
let positionSymbols = [];
let isLoopRunning = false;
let loopInterval = null;

// 时间处理函数
function formatBeijingTime(isoString) {
    if (!isoString) return '';
    
    try {
        const date = new Date(isoString);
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
        return isoString;
    }
}

function formatBeijingTimeShort(isoString) {
    if (!isoString) return '';
    
    try {
        const date = new Date(isoString);
        // 转换为北京时间 (UTC+8)
        const beijingTime = new Date(date.getTime() + (8 * 60 * 60 * 1000));
        return beijingTime.toLocaleString('zh-CN', {
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            hour12: false
        });
    } catch (error) {
        console.error('时间格式化错误:', error);
        return isoString;
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    loadGridStrategies();
    loadGridOperations();
    loadGridSummary();
    loadPositionSymbols();
    checkLoopStatus();
    
    // 设置自动刷新（每30秒）
    setInterval(function() {
        loadGridStrategies();
        loadGridOperations();
        loadGridSummary();
        checkLoopStatus();
    }, 30 * 1000);
});

/**
 * 加载网格策略数据
 */
async function loadGridStrategies() {
    try {
        showLoadingState('strategies');
        
        const response = await fetch('/api/grid-strategies');
        const result = await response.json();
        
        if (result.success) {
            strategiesData = result.data || [];
            displayStrategiesData(strategiesData);
            updateLastUpdateTime(result.timestamp);
        } else {
            showError('加载网格策略失败: ' + result.message);
        }
    } catch (error) {
        console.error('加载网格策略错误:', error);
        showError('网络错误，请检查连接');
    } finally {
        hideLoadingState('strategies');
    }
}

/**
 * 加载网格操作记录
 */
async function loadGridOperations() {
    try {
        showLoadingState('operations');
        
        const response = await fetch('/api/grid-operations?limit=50');
        const result = await response.json();
        
        if (result.success) {
            operationsData = result.data || [];
            displayOperationsData(operationsData);
        } else {
            console.error('加载网格操作记录失败:', result.message);
        }
    } catch (error) {
        console.error('加载网格操作记录错误:', error);
    } finally {
        hideLoadingState('operations');
    }
}

/**
 * 加载网格策略摘要
 */
async function loadGridSummary() {
    try {
        const response = await fetch('/api/grid-strategies/summary');
        const result = await response.json();
        
        if (result.success) {
            summaryData = result.data || {};
            displaySummaryData(summaryData);
        } else {
            console.error('加载网格策略摘要失败:', result.message);
        }
    } catch (error) {
        console.error('加载网格策略摘要错误:', error);
    }
}

/**
 * 显示策略数据
 */
function displayStrategiesData(strategies) {
    const tbody = document.getElementById('strategiesTableBody');
    
    if (!strategies || strategies.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="13" class="text-center text-muted">
                    <div class="empty-state">
                        <i class="fas fa-th"></i>
                        <h5>暂无网格策略</h5>
                        <p>点击"创建策略"按钮创建新的网格策略</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = strategies.map(strategy => {
        const sideClass = strategy.side === 'long' ? 'side-long' : 'side-short';
        const sideText = strategy.side === 'long' ? '多头' : '空头';
        
        const statusClass = strategy.is_active ? 'status-active' : 'status-inactive';
        const statusText = strategy.is_active ? '活跃' : '暂停';
        
        const profitClass = strategy.total_profit > 0 ? 'number-positive' : 
                           strategy.total_profit < 0 ? 'number-negative' : 'number-neutral';
        
        const lastOperationTime = strategy.last_operation_time ? 
            formatBeijingTime(strategy.last_operation_time) : '-';
        
        const createdTime = formatBeijingTime(strategy.created_at);
        
        return `
            <tr class="fade-in">
                <td><strong>${strategy.symbol}</strong></td>
                <td><span class="${sideClass}">${sideText}</span></td>
                <td><span class="${statusClass}">${statusText}</span></td>
                <td class="number-neutral">${(strategy.grid_percentage * 100).toFixed(1)}%</td>
                <td><span class="badge bg-secondary">${strategy.leverage}x</span></td>
                <td class="number-neutral">${formatNumber(strategy.position_amount)} USDT</td>
                <td class="number-negative">${formatNumber(strategy.loss_1_price, 8)}</td>
                <td class="number-positive">${formatNumber(strategy.profit_1_price, 8)}</td>
                <td class="text-muted">${strategy.last_operation || '-'}</td>
                <td class="number-neutral">${strategy.total_operations}</td>
                <td class="${profitClass}">${formatNumber(strategy.total_profit)} USDT</td>
                <td class="text-muted small">${createdTime}</td>
                <td>
                    <div class="btn-group-actions">
                        <button class="btn btn-sm btn-outline-success" onclick="executeSingleStrategy('${strategy.symbol}')" title="执行该币种策略">
                            <i class="fas fa-play"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-primary" onclick="editStrategy(${strategy.id})" title="编辑策略">
                            <i class="fas fa-edit"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-danger" onclick="deleteStrategy(${strategy.id})" title="删除策略">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}

/**
 * 显示操作记录数据
 */
function displayOperationsData(operations) {
    const tbody = document.getElementById('operationsTableBody');
    
    if (!operations || operations.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="10" class="text-center text-muted">
                    <div class="empty-state">
                        <i class="fas fa-history"></i>
                        <h5>暂无操作记录</h5>
                        <p>执行网格策略后将显示操作记录</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = operations.map(operation => {
        const sideClass = operation.side === 'long' ? 'side-long' : 'side-short';
        const sideText = operation.side === 'long' ? '多头' : '空头';
        
        const operationClass = operation.operation === 'buy' ? 'operation-buy' : 'operation-sell';
        const operationText = operation.operation === 'buy' ? '买入' : '卖出';
        
        const statusClass = `status-${operation.status}`;
        const statusText = operation.status === 'filled' ? '已成交' : 
                          operation.status === 'pending' ? '待成交' : '失败';
        
        const createdTime = formatBeijingTime(operation.created_at);
        
        return `
            <tr class="fade-in">
                <td class="text-muted small">${createdTime}</td>
                <td><strong>${operation.symbol}</strong></td>
                <td><span class="${sideClass}">${sideText}</span></td>
                <td><span class="${operationClass}">${operationText}</span></td>
                <td class="text-muted">${operation.order_side}</td>
                <td class="number-neutral">${formatNumber(operation.usdt_amount)} USDT</td>
                <td class="number-neutral">${formatNumber(operation.current_price, 8)}</td>
                <td class="number-loss">${formatNumber(operation.loss_trigger_price || 0, 8)}</td>
                <td class="number-profit">${formatNumber(operation.profit_trigger_price || 0, 8)}</td>
                <td class="text-muted small">${operation.order_id || '-'}</td>
                <td><span class="${statusClass}">${statusText}</span></td>
            </tr>
        `;
    }).join('');
}

/**
 * 显示摘要数据
 */
function displaySummaryData(summary) {
    document.getElementById('totalStrategies').textContent = summary.total_strategies || 0;
    document.getElementById('activeStrategies').textContent = summary.active_strategies || 0;
    document.getElementById('totalOperations').textContent = summary.total_operations || 0;
    
    const totalProfit = summary.total_profit || 0;
    const profitElement = document.getElementById('totalProfit');
    profitElement.textContent = formatNumber(totalProfit) + ' USDT';
    profitElement.className = 'mb-0 ' + (totalProfit > 0 ? 'number-positive' : totalProfit < 0 ? 'number-negative' : 'number-neutral');
}

/**
 * 执行网格策略
 */
async function executeGridStrategy() {
    try {
        // 显示加载模态框
        const loadingModal = new bootstrap.Modal(document.getElementById('loadingModal'));
        loadingModal.show();
        
        const response = await fetch('/api/grid-strategies/execute', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        // 隐藏加载模态框
        loadingModal.hide();
        
        if (result.success) {
            showSuccess('网格策略执行完成！');
            
            // 更新数据
            if (result.data) {
                strategiesData = result.data.strategies || [];
                operationsData = result.data.operations || [];
                summaryData = result.data.summary || {};
                
                displayStrategiesData(strategiesData);
                displayOperationsData(operationsData);
                displaySummaryData(summaryData);
            }
            
            updateLastUpdateTime(result.timestamp);
        } else {
            showError('执行失败: ' + result.message);
        }
    } catch (error) {
        console.error('执行网格策略错误:', error);
        showError('网络错误，请检查连接');
        
        // 确保隐藏加载模态框
        const loadingModal = bootstrap.Modal.getInstance(document.getElementById('loadingModal'));
        if (loadingModal) {
            loadingModal.hide();
        }
    }
}

/**
 * 打开创建策略模态框
 */
function openCreateStrategyModal() {
    // 清空表单
    document.getElementById('createStrategyForm').reset();
    document.getElementById('gridPercentage').value = '0.1';
    document.getElementById('marginMode').value = 'cross';
    document.getElementById('leverage').value = '10';
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('createStrategyModal'));
    modal.show();
}

/**
 * 创建策略
 */
async function createStrategy() {
    try {
        const formData = {
            symbol: document.getElementById('strategySymbol').value.trim(),
            side: document.getElementById('strategySide').value,
            grid_percentage: parseFloat(document.getElementById('gridPercentage').value),
            margin_mode: document.getElementById('marginMode').value,
            leverage: document.getElementById('leverage').value.trim()
        };
        
        // 验证表单
        if (!formData.symbol || !formData.side) {
            showError('请填写所有必填字段');
            return;
        }
        
        const response = await fetch('/api/grid-strategies', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showSuccess('策略创建成功！');
            
            // 关闭模态框
            const modal = bootstrap.Modal.getInstance(document.getElementById('createStrategyModal'));
            modal.hide();
            
            // 刷新数据
            loadGridStrategies();
            loadGridSummary();
        } else {
            showError('创建失败: ' + result.message);
        }
    } catch (error) {
        console.error('创建策略错误:', error);
        showError('网络错误，请检查连接');
    }
}

/**
 * 编辑策略
 */
function editStrategy(strategyId) {
    const strategy = strategiesData.find(s => s.id === strategyId);
    if (!strategy) {
        showError('策略不存在');
        return;
    }
    
    // 填充表单
    document.getElementById('editStrategyId').value = strategy.id;
    document.getElementById('editGridPercentage').value = strategy.grid_percentage;
    document.getElementById('editMarginMode').value = strategy.margin_mode;
    document.getElementById('editLeverage').value = strategy.leverage;
    document.getElementById('editIsActive').checked = strategy.is_active;
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('editStrategyModal'));
    modal.show();
}

/**
 * 更新策略
 */
async function updateStrategy() {
    try {
        const strategyId = document.getElementById('editStrategyId').value;
        const formData = {
            grid_percentage: parseFloat(document.getElementById('editGridPercentage').value),
            margin_mode: document.getElementById('editMarginMode').value,
            leverage: document.getElementById('editLeverage').value.trim(),
            is_active: document.getElementById('editIsActive').checked
        };
        
        const response = await fetch(`/api/grid-strategies/${strategyId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showSuccess('策略更新成功！');
            
            // 关闭模态框
            const modal = bootstrap.Modal.getInstance(document.getElementById('editStrategyModal'));
            modal.hide();
            
            // 刷新数据
            loadGridStrategies();
            loadGridSummary();
        } else {
            showError('更新失败: ' + result.message);
        }
    } catch (error) {
        console.error('更新策略错误:', error);
        showError('网络错误，请检查连接');
    }
}

/**
 * 删除策略
 */
async function deleteStrategy(strategyId) {
    try {
        const confirmed = await Swal.fire({
            title: '确认删除',
            text: '确定要删除这个网格策略吗？',
            icon: 'warning',
            showCancelButton: true,
            confirmButtonText: '删除',
            cancelButtonText: '取消',
            confirmButtonColor: '#dc3545'
        });
        
        if (!confirmed.isConfirmed) {
            return;
        }
        
        const response = await fetch(`/api/grid-strategies/${strategyId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showSuccess('策略删除成功！');
            
            // 刷新数据
            loadGridStrategies();
            loadGridSummary();
        } else {
            showError('删除失败: ' + result.message);
        }
    } catch (error) {
        console.error('删除策略错误:', error);
        showError('网络错误，请检查连接');
    }
}

/**
 * 格式化数字
 */
function formatNumber(num, decimals = 2) {
    if (num === null || num === undefined || isNaN(num)) return '0.00';
    
    const formatted = parseFloat(num).toFixed(decimals);
    
    // 添加千分位分隔符
    if (decimals === 2) {
        return formatted.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    }
    
    return formatted;
}

/**
 * 更新最后更新时间
 */
function updateLastUpdateTime(timestamp) {
    const element = document.getElementById('lastUpdate');
    if (element && timestamp) {
        const updateTime = formatBeijingTime(timestamp);
        element.textContent = `最后更新: ${updateTime}`;
    }
}

/**
 * 显示加载状态
 */
function showLoadingState(type) {
    const tbody = document.getElementById(type === 'strategies' ? 'strategiesTableBody' : 'operationsTableBody');
    tbody.innerHTML = `
        <tr class="loading-row">
            <td colspan="${type === 'strategies' ? '13' : '10'}" class="text-center">
                <i class="fas fa-spinner fa-spin me-2"></i>加载中...
            </td>
        </tr>
    `;
}

/**
 * 隐藏加载状态
 */
function hideLoadingState(type) {
    // 加载状态会在display函数中被替换
}

/**
 * 显示成功消息
 */
function showSuccess(message) {
    Swal.fire({
        icon: 'success',
        title: '成功',
        text: message,
        timer: 2000,
        showConfirmButton: false
    });
}

/**
 * 显示错误消息
 */
function showError(message) {
    Swal.fire({
        icon: 'error',
        title: '错误',
        text: message,
        confirmButtonText: '确定'
    });
}

/**
 * 加载仓位币种列表
 */
async function loadPositionSymbols() {
    try {
        const response = await fetch('/api/grid-strategies/position-symbols');
        const result = await response.json();
        
        if (result.success) {
            positionSymbols = result.data || [];
            updateSymbolSelect();
        } else {
            console.error('加载仓位币种列表失败:', result.message);
        }
    } catch (error) {
        console.error('加载仓位币种列表错误:', error);
    }
}

/**
 * 更新币种选择下拉框
 */
function updateSymbolSelect() {
    const select = document.getElementById('strategySymbol');
    if (!select) return;
    
    // 清空现有选项（保留第一个默认选项）
    select.innerHTML = '<option value="">请选择币种</option>';
    
    // 添加币种选项
    positionSymbols.forEach(symbol => {
        const option = document.createElement('option');
        option.value = symbol.symbol;
        option.textContent = `${symbol.symbol} (${symbol.side === 'long' ? '多头' : '空头'}) - ROI: ${(symbol.roi * 100).toFixed(2)}%`;
        select.appendChild(option);
    });
}

/**
 * 切换网格循环执行
 */
function toggleGridLoop() {
    if (isLoopRunning) {
        stopGridLoop();
    } else {
        openLoopSettingsModal();
    }
}

/**
 * 打开循环执行设置模态框
 */
function openLoopSettingsModal() {
    const modal = new bootstrap.Modal(document.getElementById('loopSettingsModal'));
    modal.show();
}

/**
 * 确认循环执行设置
 */
async function confirmLoopSettings() {
    try {
        const interval = parseInt(document.getElementById('loopInterval').value);
        const autoStart = document.getElementById('autoStart').checked;
        
        if (interval < 5 || interval > 300) {
            showError('执行间隔必须在5-300秒之间');
            return;
        }
        
        // 关闭设置模态框
        const modal = bootstrap.Modal.getInstance(document.getElementById('loopSettingsModal'));
        modal.hide();
        
        if (autoStart) {
            await startGridLoop(interval);
        } else {
            showSuccess('循环执行设置已保存，点击"启动循环"按钮开始执行');
        }
    } catch (error) {
        console.error('确认循环设置错误:', error);
        showError('设置失败，请重试');
    }
}

/**
 * 启动网格循环执行
 */
async function startGridLoop(interval = 60) {
    try {
        const response = await fetch('/api/grid-strategies/start-loop', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ interval: interval })
        });
        
        const result = await response.json();
        
        if (result.success) {
            isLoopRunning = true;
            updateLoopButton();
            
            showSuccess(`网格策略循环执行已启动，间隔: ${interval}秒`);
        } else {
            showError('启动循环执行失败: ' + result.message);
        }
    } catch (error) {
        console.error('启动循环执行错误:', error);
        showError('网络错误，请检查连接');
    }
}

/**
 * 停止网格循环执行
 */
async function stopGridLoop() {
    try {
        const response = await fetch('/api/grid-strategies/stop-loop', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            isLoopRunning = false;
            updateLoopButton();
            
            showSuccess('网格策略循环执行已停止');
        } else {
            showError('停止循环执行失败: ' + result.message);
        }
    } catch (error) {
        console.error('停止循环执行错误:', error);
        showError('网络错误，请检查连接');
    }
}

/**
 * 更新循环按钮状态
 */
function updateLoopButton() {
    const button = document.getElementById('loopButton');
    if (!button) return;
    
    if (isLoopRunning) {
        button.innerHTML = '<i class="fas fa-stop me-2"></i>停止循环';
        button.className = 'btn btn-danger';
    } else {
        button.innerHTML = '<i class="fas fa-sync-alt me-2"></i>启动循环';
        button.className = 'btn btn-warning';
    }
}

/**
 * 打开日志查看模态框
 */
function openLogModal() {
    const modal = new bootstrap.Modal(document.getElementById('logModal'));
    modal.show();
    
    // 加载日志数据
    loadLogData();
}

/**
 * 加载日志数据
 */
async function loadLogData() {
    try {
        const response = await fetch('/api/grid-operations?limit=100');
        const result = await response.json();
        
        if (result.success) {
            displayLogData(result.data || []);
            updateLogFilters(result.data || []);
        } else {
            console.error('加载日志数据失败:', result.message);
        }
    } catch (error) {
        console.error('加载日志数据错误:', error);
    }
}

/**
 * 显示日志数据
 */
function displayLogData(logs) {
    const tbody = document.getElementById('logTableBody');
    if (!tbody) return;
    
    if (!logs || logs.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="10" class="text-center text-muted">
                    <div class="empty-state">
                        <i class="fas fa-file-alt"></i>
                        <h5>暂无日志记录</h5>
                        <p>执行网格策略后将显示日志记录</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = logs.map(log => {
        const sideClass = log.side === 'long' ? 'side-long' : 'side-short';
        const sideText = log.side === 'long' ? '多头' : '空头';
        
        const operationClass = log.operation === 'buy' ? 'operation-buy' : 'operation-sell';
        const operationText = log.operation === 'buy' ? '买入' : '卖出';
        
        const statusClass = `status-${log.status}`;
        const statusText = log.status === 'filled' ? '已成交' : 
                          log.status === 'pending' ? '待成交' : '失败';
        
        const createdTime = formatBeijingTime(log.created_at);
        
        return `
            <tr class="fade-in">
                <td class="text-muted small">${createdTime}</td>
                <td><strong>${log.symbol}</strong></td>
                <td><span class="${sideClass}">${sideText}</span></td>
                <td><span class="${operationClass}">${operationText}</span></td>
                <td class="number-neutral">${formatNumber(log.usdt_amount)} USDT</td>
                <td class="number-neutral">${formatNumber(log.current_price, 8)}</td>
                <td class="number-loss">${formatNumber(log.loss_trigger_price || 0, 8)}</td>
                <td class="number-profit">${formatNumber(log.profit_trigger_price || 0, 8)}</td>
                <td><span class="${statusClass}">${statusText}</span></td>
                <td class="text-muted small">${log.error_message || '-'}</td>
            </tr>
        `;
    }).join('');
}

/**
 * 更新日志筛选器
 */
function updateLogFilters(logs) {
    // 更新币种筛选器
    const symbolFilter = document.getElementById('logSymbolFilter');
    if (symbolFilter) {
        const symbols = [...new Set(logs.map(log => log.symbol))].sort();
        symbolFilter.innerHTML = '<option value="">全部币种</option>';
        symbols.forEach(symbol => {
            const option = document.createElement('option');
            option.value = symbol;
            option.textContent = symbol;
            symbolFilter.appendChild(option);
        });
    }
}

/**
 * 刷新日志
 */
function refreshLogs() {
    loadLogData();
    showSuccess('日志已刷新');
}

/**
 * 检查循环执行状态
 */
async function checkLoopStatus() {
    try {
        const response = await fetch('/api/grid-strategies/loop-status');
        const result = await response.json();
        
        if (result.success && result.data) {
            // 更新循环状态
            isLoopRunning = result.data.is_running;
            updateLoopButton();
            
            // 更新按钮文本显示更多信息
            if (isLoopRunning) {
                const button = document.getElementById('loopButton');
                if (button) {
                    const lastExecution = result.data.last_execution ? 
                        new Date(result.data.last_execution).toLocaleTimeString('zh-CN') : '未执行';
                    button.title = `循环执行中 - 间隔: ${result.data.interval}秒, 执行次数: ${result.data.execution_count}, 上次执行: ${lastExecution}`;
                }
            }
        } else {
            // 没有循环在运行
            isLoopRunning = false;
            updateLoopButton();
        }
    } catch (error) {
        console.error('检查循环状态错误:', error);
    }
}

/**
 * 执行单个币种的网格策略
 */
async function executeSingleStrategy(symbol) {
    try {
        // 显示确认对话框
        const confirmed = await Swal.fire({
            title: '确认执行',
            text: `确定要执行 ${symbol} 的网格策略吗？`,
            icon: 'question',
            showCancelButton: true,
            confirmButtonText: '执行',
            cancelButtonText: '取消',
            confirmButtonColor: '#28a745'
        });
        
        if (!confirmed.isConfirmed) {
            return;
        }
        
        // 显示加载提示
        Swal.fire({
            title: '正在执行...',
            text: `执行 ${symbol} 的网格策略`,
            allowOutsideClick: false,
            showConfirmButton: false,
            didOpen: () => {
                Swal.showLoading();
            }
        });
        
        // 执行网格策略
        const response = await fetch('/api/grid-strategies/execute', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        // 关闭加载提示
        Swal.close();
        
        if (result.success) {
            showSuccess(`${symbol} 的网格策略执行完成！`);
            
            // 刷新数据
            loadGridStrategies();
            loadGridOperations();
            loadGridSummary();
        } else {
            showError(`执行失败: ${result.message}`);
        }
    } catch (error) {
        Swal.close();
        console.error('执行单个策略错误:', error);
        showError('网络错误，请检查连接');
    }
}

// ==================== 日志清理功能 ====================

function openLogCleanupModal() {
    // 打开日志清理模态框
    const modal = new bootstrap.Modal(document.getElementById('logCleanupModal'));
    modal.show();
    
    // 加载日志统计信息
    loadLogStatistics();
}

function loadLogStatistics() {
    // 获取日志统计信息
    fetch('/api/logs/statistics')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayLogStatistics(data.data);
            } else {
                showAlert('获取日志统计失败: ' + data.message, 'danger');
            }
        })
        .catch(error => {
            console.error('获取日志统计失败:', error);
            showAlert('获取日志统计失败: ' + error.message, 'danger');
        });
}

function displayLogStatistics(statistics) {
    // 显示日志统计信息
    document.getElementById('totalLogs').textContent = statistics.user.all || 0;
    document.getElementById('recentLogs').textContent = statistics.recent_7_days.all || 0;
    document.getElementById('gridOps').textContent = statistics.user.grid_operations || 0;
}

function confirmLogCleanup() {
    // 确认日志清理
    const daysValue = document.getElementById('cleanupDays').value;
    const hoursValue = document.getElementById('cleanupHours').value;
    const cleanupAll = document.getElementById('cleanupAllLogs').checked;
    const logTypes = [];
    
    // 获取选中的日志类型
    if (document.getElementById('cleanupSystem').checked) {
        logTypes.push('SYSTEM');
    }
    if (document.getElementById('cleanupApi').checked) {
        logTypes.push('API');
    }
    if (document.getElementById('cleanupGrid').checked) {
        logTypes.push('GRID_OPERATION');
    }
    
    if (logTypes.length === 0) {
        showAlert('请至少选择一种日志类型', 'warning');
        return;
    }
    
    // 验证时间设置
    if (!cleanupAll) {
        if (!daysValue && !hoursValue) {
            showAlert('请选择清理时间范围（天数或小时数）或选择"清理所有日志"', 'warning');
            return;
        }
        
        if (daysValue && hoursValue) {
            showAlert('请只选择一种时间范围（天数或小时数），不要同时选择', 'warning');
            return;
        }
    }
    
    // 构建确认消息
    let timeDesc = '';
    let cleanupData = {};
    
    if (cleanupAll) {
        timeDesc = '所有日志';
        cleanupData.cleanup_all = true;
    } else if (daysValue) {
        const days = parseInt(daysValue);
        timeDesc = `${days} 天前`;
        cleanupData.days = days;
    } else {
        const hours = parseFloat(hoursValue);
        if (hours < 1) {
            // 小于1小时的情况
            if (hours === 0.5) {
                timeDesc = '30分钟内';
            } else {
                timeDesc = `${Math.round(hours * 60)} 分钟内`;
            }
        } else {
            timeDesc = `${hours} 小时内`;
        }
        cleanupData.hours = hours;
    }
    
    const confirmMessage = `确定要清理 ${timeDesc} 的日志吗？\n\n这将清理以下类型的日志：\n${logTypes.join(', ')}\n\n此操作不可恢复！`;
    
    if (confirm(confirmMessage)) {
        executeLogCleanup(cleanupData, logTypes);
    }
}

function executeLogCleanup(cleanupData, logTypes) {
    // 执行日志清理
    cleanupData.log_types = logTypes;
    
    // 显示加载状态
    const confirmButton = document.querySelector('#logCleanupModal .btn-danger');
    const originalText = confirmButton.innerHTML;
    confirmButton.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>清理中...';
    confirmButton.disabled = true;
    
    fetch('/api/logs/cleanup', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(cleanupData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert(data.message, 'success');
            
            // 关闭模态框
            const modal = bootstrap.Modal.getInstance(document.getElementById('logCleanupModal'));
            modal.hide();
            
            // 刷新日志统计
            loadLogStatistics();
            
            // 如果日志查看模态框是打开的，刷新日志数据
            const logModal = bootstrap.Modal.getInstance(document.getElementById('logModal'));
            if (logModal && logModal._isShown) {
                loadLogData();
            }
        } else {
            showAlert('日志清理失败: ' + data.message, 'danger');
        }
    })
    .catch(error => {
        console.error('日志清理失败:', error);
        showAlert('日志清理失败: ' + error.message, 'danger');
    })
    .finally(() => {
        // 恢复按钮状态
        confirmButton.innerHTML = originalText;
        confirmButton.disabled = false;
    });
}
