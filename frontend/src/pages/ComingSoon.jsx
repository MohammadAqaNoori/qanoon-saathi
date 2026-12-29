import { Hammer } from 'lucide-react'
import { EmptyState, Panel, PageHeader } from '../components/ui'

export default function ComingSoon({ title = 'This section' }) {
  return (
    <>
      <PageHeader title={title} />
      <Panel><EmptyState icon={Hammer} title="Not built yet">This part of Qanoon Saathi is still being developed.</EmptyState></Panel>
    </>
  )
}
