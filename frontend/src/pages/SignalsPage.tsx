import { useEffect, useState } from 'react';
import { Card, Table, Select, Space, Tag, Button, Modal, Form, Input, InputNumber, message, Empty } from 'antd';
import { PlusOutlined } from '@ant-design/icons';
import { useProjectStore } from '@/stores/projectStore';
import { signalAPI } from '@/services/api';
import type { Signal } from '@/types';

const busColors: Record<string, string> = { CAN: 'blue', LIN: 'green', CANFD: 'orange', Ethernet: 'purple' };

export default function SignalsPage() {
  const { projects, currentProject, setCurrentProject, fetchProjects } = useProjectStore();
  const [signals, setSignals] = useState<Signal[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();
  const [busFilter, setBusFilter] = useState<string | undefined>();
  const [search, setSearch] = useState('');

  useEffect(() => { if (!projects.length) fetchProjects(); }, [projects.length, fetchProjects]);

  useEffect(() => { if (currentProject) loadSignals(); }, [currentProject, busFilter]);

  const loadSignals = async () => {
    if (!currentProject) return;
    setLoading(true);
    try {
      const res = await signalAPI.list(currentProject.id, { bus_type: busFilter, search, limit: 200 });
      setSignals(res.data.items);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (values: any) => {
    try {
      await signalAPI.create({ ...values, project_id: currentProject!.id });
      message.success('信号创建成功');
      setModalOpen(false);
      form.resetFields();
      loadSignals();
    } catch {
      message.error('创建失败');
    }
  };

  const columns = [
    { title: '信号名', dataIndex: 'signal_name', key: 'signal_name' },
    { title: '总线', dataIndex: 'bus_type', key: 'bus_type', width: 80, render: (t: string) => <Tag color={busColors[t]}>{t}</Tag> },
    { title: '消息名', dataIndex: 'message_name', key: 'message_name' },
    { title: 'Msg ID', dataIndex: 'message_id', key: 'message_id', width: 80 },
    { title: '起始位', dataIndex: 'start_bit', key: 'start_bit', width: 70 },
    { title: '长度', dataIndex: 'length', key: 'length', width: 60 },
    { title: '范围', key: 'range', width: 120, render: (_: any, r: Signal) => r.min_value != null && r.max_value != null ? `[${r.min_value}, ${r.max_value}]` : '-' },
    { title: '单位', dataIndex: 'unit', key: 'unit', width: 60 },
    { title: '描述', dataIndex: 'description', key: 'description', ellipsis: true },
    {
      title: '操作', key: 'actions', width: 100,
      render: (_: any, record: Signal) => (
        <Button type="link" size="small" danger onClick={async () => { await signalAPI.delete(record.id); loadSignals(); }}>删除</Button>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="信号管理"
        extra={
          <Space>
            <Select style={{ width: 240 }} placeholder="选择项目" value={currentProject?.id} onChange={(id) => setCurrentProject(projects.find(p => p.id === id) || null)} options={projects.map(p => ({ label: p.name, value: p.id }))} />
            <Select style={{ width: 100 }} placeholder="总线类型" allowClear value={busFilter} onChange={setBusFilter} options={['CAN', 'LIN', 'CANFD', 'Ethernet'].map(v => ({ label: v, value: v }))} />
            <Input.Search placeholder="搜索信号..." value={search} onChange={e => setSearch(e.target.value)} onSearch={loadSignals} style={{ width: 200 }} />
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>添加信号</Button>
          </Space>
        }
      >
        {currentProject ? (
          <Table dataSource={signals} columns={columns} rowKey="id" loading={loading} pagination={{ pageSize: 50 }} scroll={{ x: 1000 }} />
        ) : (
          <Empty description="请先选择项目" />
        )}
      </Card>

      <Modal title="添加信号" open={modalOpen} onCancel={() => setModalOpen(false)} onOk={() => form.submit()} okText="创建" width={600}>
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="signal_name" label="信号名" rules={[{ required: true }]}><Input placeholder="例如：VehSpd_Val" /></Form.Item>
          <Space style={{ width: '100%' }} size={16}>
            <Form.Item name="bus_type" label="总线类型" initialValue="CAN"><Select options={['CAN', 'LIN', 'CANFD', 'Ethernet'].map(v => ({ label: v, value: v }))} style={{ width: 120 }} /></Form.Item>
            <Form.Item name="message_name" label="消息名"><Input placeholder="MSG_Name" /></Form.Item>
            <Form.Item name="message_id" label="消息ID"><Input placeholder="0x123" /></Form.Item>
          </Space>
          <Space style={{ width: '100%' }} size={16}>
            <Form.Item name="start_bit" label="起始位"><InputNumber min={0} /></Form.Item>
            <Form.Item name="length" label="长度(bit)"><InputNumber min={1} /></Form.Item>
            <Form.Item name="unit" label="单位"><Input placeholder="km/h" /></Form.Item>
          </Space>
          <Space style={{ width: '100%' }} size={16}>
            <Form.Item name="min_value" label="最小值"><InputNumber /></Form.Item>
            <Form.Item name="max_value" label="最大值"><InputNumber /></Form.Item>
          </Space>
          <Form.Item name="description" label="描述"><Input.TextArea rows={2} /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
