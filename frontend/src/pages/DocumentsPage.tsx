import { useEffect, useState } from 'react';
import { Card, Table, Button, Upload, message, Tag, Select, Space, Progress, Empty } from 'antd';
import { UploadOutlined, SyncOutlined, FileExcelOutlined, FileWordOutlined, FilePdfOutlined } from '@ant-design/icons';
import { useProjectStore } from '@/stores/projectStore';
import { documentAPI } from '@/services/api';
import type { Document } from '@/types';

const typeIcons: Record<string, any> = { excel: <FileExcelOutlined style={{ color: '#52c41a' }} />, word: <FileWordOutlined style={{ color: '#1890ff' }} />, pdf: <FilePdfOutlined style={{ color: '#ff4d4f' }} /> };
const statusMap: Record<string, { color: string; label: string }> = {
  pending: { color: 'default', label: '待解析' },
  parsing: { color: 'processing', label: '解析中' },
  parsed: { color: 'success', label: '已解析' },
  failed: { color: 'error', label: '解析失败' },
};

export default function DocumentsPage() {
  const { projects, currentProject, setCurrentProject, fetchProjects } = useProjectStore();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => { if (!projects.length) fetchProjects(); }, [projects.length, fetchProjects]);

  useEffect(() => {
    if (currentProject) loadDocuments();
  }, [currentProject]);

  const loadDocuments = async () => {
    if (!currentProject) return;
    setLoading(true);
    try {
      const res = await documentAPI.list(currentProject.id);
      setDocuments(res.data.items);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (file: File) => {
    if (!currentProject) { message.warning('请先选择项目'); return false; }
    try {
      await documentAPI.upload(currentProject.id, file);
      message.success('上传成功');
      loadDocuments();
    } catch {
      message.error('上传失败');
    }
    return false;
  };

  const handleParse = async (docId: number) => {
    try {
      await documentAPI.parse(docId);
      message.success('解析任务已提交');
      setTimeout(loadDocuments, 2000);
    } catch {
      message.error('解析提交失败');
    }
  };

  const columns = [
    { title: '文件名', dataIndex: 'original_filename', key: 'name', render: (name: string, record: Document) => <Space>{typeIcons[record.doc_type]}{name}</Space> },
    { title: '类型', dataIndex: 'doc_type', key: 'type', render: (t: string) => t.toUpperCase() },
    { title: '大小', dataIndex: 'file_size', key: 'size', render: (s: number) => `${(s / 1024).toFixed(1)} KB` },
    { title: '版本', dataIndex: 'version', key: 'version' },
    { title: '状态', dataIndex: 'parse_status', key: 'status', render: (s: string) => { const info = statusMap[s] || { color: 'default', label: s }; return <Tag color={info.color}>{info.label}</Tag>; } },
    { title: '上传时间', dataIndex: 'created_at', key: 'created_at', render: (t: string) => new Date(t).toLocaleString('zh-CN') },
    {
      title: '操作', key: 'actions',
      render: (_: any, record: Document) => (
        <Space>
          {record.parse_status === 'pending' && <Button size="small" icon={<SyncOutlined />} onClick={() => handleParse(record.id)}>解析</Button>}
          {record.parse_status === 'failed' && <Button size="small" icon={<SyncOutlined />} onClick={() => handleParse(record.id)}>重试</Button>}
          <Button size="small" danger onClick={async () => { await documentAPI.delete(record.id); loadDocuments(); }}>删除</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="文档管理"
        extra={
          <Space>
            <Select
              style={{ width: 240 }}
              placeholder="选择项目"
              value={currentProject?.id}
              onChange={(id) => setCurrentProject(projects.find(p => p.id === id) || null)}
              options={projects.map(p => ({ label: p.name, value: p.id }))}
            />
            <Upload beforeUpload={handleUpload} showUploadList={false} accept=".xlsx,.xls,.docx,.doc,.pdf">
              <Button type="primary" icon={<UploadOutlined />}>上传文档</Button>
            </Upload>
          </Space>
        }
      >
        {currentProject ? (
          <Table dataSource={documents} columns={columns} rowKey="id" loading={loading} locale={{ emptyText: <Empty description="暂无文档" /> }} />
        ) : (
          <Empty description="请先选择项目" />
        )}
      </Card>
    </div>
  );
}
