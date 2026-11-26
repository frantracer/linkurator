import type {Metadata} from 'next';
import AdminPageComponent from './components/AdminPage';

export const metadata: Metadata = {
  title: 'Linkurator',
};

export default function AdminPage() {
  return <AdminPageComponent/>
}
