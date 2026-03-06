import { Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { Layout, Menu, Button, Dropdown, Avatar, Spin } from 'antd';
import {
  DashboardOutlined, FileTextOutlined, UnorderedListOutlined,
  ExperimentOutlined, ApiOutlined, AuditOutlined, LogoutOutlined,
  UserOutlined, MenuFoldOutlined, MenuUnfoldOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '@/stores/authStore';
import LoginPage from '@/pages/LoginPage';
import Dashboard from '@/pages/Dashboard';
import DocumentsPage from '@/pages/DocumentsPage';
import RequirementsPage from '@/pages/RequirementsPage';
import TestCasesPage from '@/pages/TestCasesPage';
import SignalsPage from '@/pages/SignalsPage';
import TraceMatrixPage from '@/pages/TraceMatrixPage';

const { Header, Sider, Content } = Layout;

function AppLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const [collapsed, setCollapsed] = useState(false);

  const menuItems = [
    { key: '/dashboard', icon: <DashboardOutlined />, label: '项目仪表盘' },
    { key: '/documents', icon: <FileTextOutlined />, label: '文档管理' },
    { key: '/requirements', icon: <UnorderedListOutlined />, label: '需求管理' },
    { key: '/testcases', icon: <ExperimentOutlined />, label: '测试用例' },
    { key: '/signals', icon: <ApiOutlined />, label: '信号管理' },
    { key: '/trace', icon: <AuditOutlined />, label: '追溯矩阵' },
  ];

  const userMenu = {
    items: [
      { key: 'user', label: `${user?.full_name} (${user?.role})`, disabled: true },
      { type: 'divider' as const },
      { key: 'logout', icon: <LogoutOutlined />, label: '退出登录', onClick: () => { logout(); navigate('/login'); } },
    ],
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider trigger={null} collapsible collapsed={collapsed} theme="dark" width={220}>
        <div style={{ height: 64, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: collapsed ? 14 : 18, fontWeight: 'bold', letterSpacing: 2 }}>
          {collapsed ? 'CTS' : 'CTS 测试管理'}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{ padding: '0 24px', background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'space-between', boxShadow: '0 1px 4px rgba(0,0,0,0.08)' }}>
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
          />
          <Dropdown menu={userMenu} placement="bottomRight">
            <div style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8 }}>
              <Avatar icon={<UserOutlined />} style={{ backgroundColor: '#1677ff' }} />
              <span>{user?.full_name}</span>
            </div>
          </Dropdown>
        </Header>
        <Content style={{ margin: 24, padding: 24, background: '#fff', borderRadius: 8, minHeight: 280 }}>
          <Routes>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/requirements" element={<RequirementsPage />} />
            <Route path="/testcases" element={<TestCasesPage />} />
            <Route path="/signals" element={<SignalsPage />} />
            <Route path="/trace" element={<TraceMatrixPage />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

export default function App() {
  const { token, user, fetchUser } = useAuthStore();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token && !user) {
      fetchUser().finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, [token, user, fetchUser]);

  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}><Spin size="large" /></div>;
  }

  return (
    <Routes>
      <Route path="/login" element={token ? <Navigate to="/dashboard" replace /> : <LoginPage />} />
      <Route path="/*" element={token ? <AppLayout /> : <Navigate to="/login" replace />} />
    </Routes>
  );
}
