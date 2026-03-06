import { useEffect, useState } from 'react';
import { Card, Table, Select, Space, Tag, Button, message, Empty, Progress, Tooltip } from 'antd';
import { DownloadOutlined, BarChartOutlined } from '@ant-design/icons';
import { useProjectStore } from '@/stores/projectStore';
import { requirementAPI, testcaseAPI } from '@/services/api';
import api from '@/services/api';
import type { Requirement, TestCase } from '@/types';

interface TraceRow {
  id: number;
  req_code: string;
  title: string;
  module: string | null;
  testcase_count: number;
  testcase_codes: string[];
  covered: boolean;
}

export default function TraceMatrixPage() {
  const { projects, currentProject, setCurrentProject, fetchProjects } = useProjectStore();
  const [traceData, setTraceData] = useState<TraceRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({ total: 0, covered: 0, percentage: 0 });

  useEffect(() => { if (!projects.length) fetchProjects(); }, [projects.length, fetchProjects]);

  useEffect(() => {
    if (currentProject) loadTraceData();
  }, [currentProject]);

  const loadTraceData = async () => {
    if (!currentProject) return;
    setLoading(true);
    try {
      const [reqRes, tcRes] = await Promise.all([
        requirementAPI.list(currentProject.id, { limit: 500 }),
        testcaseAPI.list(currentProject.id, { limit: 500 }),
      ]);

      const requirements: Requirement[] = reqRes.data.items;
      const testcases: TestCase[] = tcRes.data.items;

      const reqTcMap: Record<number, string[]> = {};
      testcases.forEach(tc => {
        tc.requirement_ids?.forEach(reqId => {
          if (!reqTcMap[reqId]) reqTcMap[reqId] = [];
          reqTcMap[reqId].push(tc.tc_code);
        });
      });

      const rows: TraceRow[] = requirements.map(req => ({
        id: req.id,
        req_code: req.req_code,
        title: req.title,
        module: req.module,
        testcase_count: reqTcMap[req.id]?.length || 0,
        testcase_codes: reqTcMap[req.id] || [],
        covered: (reqTcMap[req.id]?.length || 0) > 0,
      }));

      setTraceData(rows);
      const covered = rows.filter(r => r.covered).length;
      setStats({
        total: rows.length,
        covered,
        percentage: rows.length > 0 ? Math.round((covered / rows.length) * 100) : 0,
      });
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async () => {
    if (!currentProject) return;
    try {
      const res = await api.get(`/projects/${currentProject.id}/export/trace-matrix`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.download = `追溯矩阵_${currentProject.name}.xlsx`;
      link.click();
      window.URL.revokeObjectURL(url);
    } catch {
      message.error('导出失败');
    }
  };

  const columns = [
    { title: '需求编号', dataIndex: 'req_code', key: 'req_code', width: 120 },
    { title: '需求标题', dataIndex: 'title', key: 'title', ellipsis: true },
    { title: '模块', dataIndex: 'module', key: 'module', width: 120 },
    { title: '用例数', dataIndex: 'testcase_count', key: 'testcase_count', width: 80, sorter: (a: TraceRow, b: TraceRow) => a.testcase_count - b.testcase_count },
    {
      title: '关联测试用例', dataIndex: 'testcase_codes', key: 'testcase_codes',
      render: (codes: string[]) => codes.length > 0
        ? <Tooltip title={codes.join(', ')}><span>{codes.slice(0, 3).join(', ')}{codes.length > 3 ? ` +${codes.length - 3}` : ''}</span></Tooltip>
        : <span style={{ color: '#999' }}>-</span>,
    },
    {
      title: '覆盖状态', dataIndex: 'covered', key: 'covered', width: 100,
      render: (covered: boolean) => covered
        ? <Tag color="success">已覆盖</Tag>
        : <Tag color="error">未覆盖</Tag>,
      filters: [{ text: '已覆盖', value: true }, { text: '未覆盖', value: false }],
      onFilter: (value: any, record: TraceRow) => record.covered === value,
    },
  ];

  return (
    <div>
      <Card style={{ marginBottom: 16 }}>
        <Space size={48} style={{ display: 'flex', justifyContent: 'center' }}>
          <div style={{ textAlign: 'center' }}>
            <Progress type="circle" percent={stats.percentage} size={120} strokeColor={stats.percentage === 100 ? '#52c41a' : stats.percentage >= 80 ? '#1677ff' : '#ff4d4f'} />
            <div style={{ marginTop: 8, fontWeight: 'bold' }}>测试覆盖率</div>
          </div>
          <div>
            <p>需求总数: <strong>{stats.total}</strong></p>
            <p>已覆盖: <strong style={{ color: '#52c41a' }}>{stats.covered}</strong></p>
            <p>未覆盖: <strong style={{ color: '#ff4d4f' }}>{stats.total - stats.covered}</strong></p>
          </div>
        </Space>
      </Card>

      <Card
        title="需求-测试用例追溯矩阵"
        extra={
          <Space>
            <Select style={{ width: 240 }} placeholder="选择项目" value={currentProject?.id} onChange={(id) => setCurrentProject(projects.find(p => p.id === id) || null)} options={projects.map(p => ({ label: p.name, value: p.id }))} />
            <Button icon={<DownloadOutlined />} onClick={handleExport}>导出Excel</Button>
          </Space>
        }
      >
        {currentProject ? (
          <Table dataSource={traceData} columns={columns} rowKey="id" loading={loading} pagination={{ pageSize: 50 }} />
        ) : (
          <Empty description="请先选择项目" />
        )}
      </Card>
    </div>
  );
}
