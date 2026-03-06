import { useEffect, useState } from 'react';
import { Card, Table, Select, Space, Tag, Button, Drawer, Descriptions, message, Modal, Checkbox, InputNumber, Steps, Empty } from 'antd';
import { RobotOutlined, CheckOutlined, CloseOutlined, EyeOutlined } from '@ant-design/icons';
import { useProjectStore } from '@/stores/projectStore';
import { testcaseAPI, requirementAPI } from '@/services/api';
import type { TestCase, Requirement } from '@/types';

const statusMap: Record<string, { color: string; label: string }> = {
  draft: { color: 'default', label: '草稿' },
  review: { color: 'processing', label: '评审中' },
  approved: { color: 'success', label: '已通过' },
  rejected: { color: 'error', label: '已驳回' },
};
const typeMap: Record<string, string> = { functional: '功能', abnormal: '异常', boundary: '边界', signal: '信号', performance: '性能' };
const genMap: Record<string, { color: string; label: string }> = { ai: { color: 'purple', label: 'AI生成' }, manual: { color: 'blue', label: '手动' } };

export default function TestCasesPage() {
  const { projects, currentProject, setCurrentProject, fetchProjects } = useProjectStore();
  const [testcases, setTestcases] = useState<TestCase[]>([]);
  const [selectedTC, setSelectedTC] = useState<TestCase | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [generateModal, setGenerateModal] = useState(false);
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [selectedReqIds, setSelectedReqIds] = useState<number[]>([]);
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(false);
  const [typeFilter, setTypeFilter] = useState<string | undefined>();
  const [statusFilter, setStatusFilter] = useState<string | undefined>();

  useEffect(() => { if (!projects.length) fetchProjects(); }, [projects.length, fetchProjects]);

  useEffect(() => {
    if (currentProject) { loadTestcases(); loadRequirements(); }
  }, [currentProject]);

  const loadTestcases = async () => {
    if (!currentProject) return;
    setLoading(true);
    try {
      const res = await testcaseAPI.list(currentProject.id, { test_type: typeFilter, status: statusFilter, limit: 200 });
      setTestcases(res.data.items);
    } finally {
      setLoading(false);
    }
  };

  const loadRequirements = async () => {
    if (!currentProject) return;
    const res = await requirementAPI.list(currentProject.id, { limit: 500 });
    setRequirements(res.data.items);
  };

  useEffect(() => { if (currentProject) loadTestcases(); }, [typeFilter, statusFilter]);

  const handleGenerate = async () => {
    if (!selectedReqIds.length) { message.warning('请选择需求'); return; }
    setGenerating(true);
    try {
      await testcaseAPI.generate({ requirement_ids: selectedReqIds, include_signal_steps: true });
      message.success('生成任务已提交，请稍后刷新查看');
      setGenerateModal(false);
      setTimeout(loadTestcases, 5000);
    } catch {
      message.error('生成失败');
    } finally {
      setGenerating(false);
    }
  };

  const handleReview = async (id: number, status: 'approved' | 'rejected') => {
    try {
      await testcaseAPI.update(id, { status });
      message.success(status === 'approved' ? '已通过' : '已驳回');
      loadTestcases();
    } catch {
      message.error('操作失败');
    }
  };

  const columns = [
    { title: '编号', dataIndex: 'tc_code', key: 'tc_code', width: 120 },
    { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true },
    { title: '类型', dataIndex: 'test_type', key: 'test_type', width: 80, render: (t: string) => typeMap[t] || t },
    { title: '优先级', dataIndex: 'priority', key: 'priority', width: 80 },
    { title: '状态', dataIndex: 'status', key: 'status', width: 100, render: (s: string) => <Tag color={statusMap[s]?.color}>{statusMap[s]?.label || s}</Tag> },
    { title: '来源', dataIndex: 'generated_by', key: 'generated_by', width: 90, render: (g: string) => <Tag color={genMap[g]?.color}>{genMap[g]?.label || g}</Tag> },
    {
      title: '操作', key: 'actions', width: 200,
      render: (_: any, record: TestCase) => (
        <Space>
          <Button type="link" size="small" icon={<EyeOutlined />} onClick={async () => { const res = await testcaseAPI.get(record.id); setSelectedTC(res.data); setDrawerOpen(true); }}>详情</Button>
          {record.status === 'review' && <>
            <Button type="link" size="small" style={{ color: '#52c41a' }} icon={<CheckOutlined />} onClick={() => handleReview(record.id, 'approved')}>通过</Button>
            <Button type="link" size="small" danger icon={<CloseOutlined />} onClick={() => handleReview(record.id, 'rejected')}>驳回</Button>
          </>}
          <Button type="link" size="small" danger onClick={async () => { await testcaseAPI.delete(record.id); loadTestcases(); }}>删除</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="测试用例管理"
        extra={
          <Space>
            <Select style={{ width: 240 }} placeholder="选择项目" value={currentProject?.id} onChange={(id) => setCurrentProject(projects.find(p => p.id === id) || null)} options={projects.map(p => ({ label: p.name, value: p.id }))} />
            <Select style={{ width: 100 }} placeholder="类型" allowClear value={typeFilter} onChange={setTypeFilter} options={Object.entries(typeMap).map(([k, v]) => ({ label: v, value: k }))} />
            <Select style={{ width: 100 }} placeholder="状态" allowClear value={statusFilter} onChange={setStatusFilter} options={Object.entries(statusMap).map(([k, v]) => ({ label: v.label, value: k }))} />
            <Button type="primary" icon={<RobotOutlined />} onClick={() => setGenerateModal(true)}>AI生成</Button>
          </Space>
        }
      >
        {currentProject ? (
          <Table dataSource={testcases} columns={columns} rowKey="id" loading={loading} pagination={{ pageSize: 50 }} />
        ) : (
          <Empty description="请先选择项目" />
        )}
      </Card>

      <Drawer title="测试用例详情" open={drawerOpen} onClose={() => setDrawerOpen(false)} width={700}>
        {selectedTC && (
          <>
            <Descriptions column={2} bordered size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="编号">{selectedTC.tc_code}</Descriptions.Item>
              <Descriptions.Item label="类型">{typeMap[selectedTC.test_type] || selectedTC.test_type}</Descriptions.Item>
              <Descriptions.Item label="标题" span={2}>{selectedTC.title}</Descriptions.Item>
              <Descriptions.Item label="前置条件" span={2}>{selectedTC.precondition || '-'}</Descriptions.Item>
              <Descriptions.Item label="优先级">{selectedTC.priority || '-'}</Descriptions.Item>
              <Descriptions.Item label="状态"><Tag color={statusMap[selectedTC.status]?.color}>{statusMap[selectedTC.status]?.label}</Tag></Descriptions.Item>
              <Descriptions.Item label="来源"><Tag color={genMap[selectedTC.generated_by]?.color}>{genMap[selectedTC.generated_by]?.label}</Tag></Descriptions.Item>
              <Descriptions.Item label="ASIL">{selectedTC.asil_level || '-'}</Descriptions.Item>
            </Descriptions>
            <Card title="测试步骤" size="small">
              <Table
                dataSource={selectedTC.steps}
                rowKey="id"
                size="small"
                pagination={false}
                columns={[
                  { title: '序号', dataIndex: 'step_order', width: 60 },
                  { title: '操作', dataIndex: 'action' },
                  { title: '预期结果', dataIndex: 'expected_result' },
                  { title: '信号名', dataIndex: 'signal_name', width: 140 },
                  { title: '信号值', dataIndex: 'signal_value', width: 100 },
                  { title: '等待(ms)', dataIndex: 'wait_time_ms', width: 80 },
                ]}
              />
            </Card>
          </>
        )}
      </Drawer>

      <Modal title="AI生成测试用例" open={generateModal} onCancel={() => setGenerateModal(false)} onOk={handleGenerate} confirmLoading={generating} okText="开始生成" width={600}>
        <div style={{ marginBottom: 16 }}>
          <p>选择需要生成测试用例的需求：</p>
          <Checkbox.Group value={selectedReqIds} onChange={(v) => setSelectedReqIds(v as number[])}>
            <Space direction="vertical" style={{ maxHeight: 400, overflow: 'auto', width: '100%' }}>
              {requirements.map(r => (
                <Checkbox key={r.id} value={r.id}>{r.req_code} - {r.title}</Checkbox>
              ))}
            </Space>
          </Checkbox.Group>
        </div>
      </Modal>
    </div>
  );
}
