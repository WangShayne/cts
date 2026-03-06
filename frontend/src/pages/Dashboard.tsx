import { useEffect, useState } from 'react';
import { Card, Row, Col, Statistic, Table, Button, Modal, Form, Input, Select, message, Tag, Empty } from 'antd';
import { PlusOutlined, ProjectOutlined, FileTextOutlined, ExperimentOutlined, CheckCircleOutlined } from '@ant-design/icons';
import { useProjectStore } from '@/stores/projectStore';
import { projectAPI } from '@/services/api';
import type { Project } from '@/types';

const statusColors: Record<string, string> = { active: 'blue', archived: 'default', completed: 'green' };
const statusLabels: Record<string, string> = { active: '进行中', archived: '已归档', completed: '已完成' };

export default function Dashboard() {
  const { projects, total, loading, fetchProjects, setCurrentProject } = useProjectStore();
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => { fetchProjects(); }, [fetchProjects]);

  const handleCreate = async (values: any) => {
    try {
      await projectAPI.create(values);
      message.success('项目创建成功');
      setModalOpen(false);
      form.resetFields();
      fetchProjects();
    } catch {
      message.error('创建失败');
    }
  };

  const totalReqs = projects.reduce((sum, p) => sum + p.requirement_count, 0);
  const totalTCs = projects.reduce((sum, p) => sum + p.testcase_count, 0);

  const columns = [
    { title: '项目名称', dataIndex: 'name', key: 'name', render: (text: string, record: Project) => <a onClick={() => setCurrentProject(record)}>{text}</a> },
    { title: '车型', dataIndex: 'vehicle_model', key: 'vehicle_model' },
    { title: '状态', dataIndex: 'status', key: 'status', render: (s: string) => <Tag color={statusColors[s]}>{statusLabels[s] || s}</Tag> },
    { title: '需求数', dataIndex: 'requirement_count', key: 'requirement_count' },
    { title: '用例数', dataIndex: 'testcase_count', key: 'testcase_count' },
    { title: '更新时间', dataIndex: 'updated_at', key: 'updated_at', render: (t: string) => new Date(t).toLocaleString('zh-CN') },
    {
      title: '操作', key: 'actions',
      render: (_: any, record: Project) => (
        <Button type="link" danger size="small" onClick={async () => { await projectAPI.delete(record.id); fetchProjects(); }}>
          删除
        </Button>
      ),
    },
  ];

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}><Card><Statistic title="项目总数" value={total} prefix={<ProjectOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="需求总数" value={totalReqs} prefix={<FileTextOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="测试用例总数" value={totalTCs} prefix={<ExperimentOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="进行中项目" value={projects.filter(p => p.status === 'active').length} prefix={<CheckCircleOutlined />} /></Card></Col>
      </Row>

      <Card
        title="项目列表"
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>新建项目</Button>}
      >
        <Table
          dataSource={projects}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ total, pageSize: 20 }}
          locale={{ emptyText: <Empty description="暂无项目" /> }}
        />
      </Card>

      <Modal title="新建项目" open={modalOpen} onCancel={() => setModalOpen(false)} onOk={() => form.submit()} okText="创建">
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="项目名称" rules={[{ required: true }]}>
            <Input placeholder="例如：XX车型仪表开发" />
          </Form.Item>
          <Form.Item name="vehicle_model" label="车型">
            <Input placeholder="例如：Model A 2025" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={3} placeholder="项目描述..." />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
