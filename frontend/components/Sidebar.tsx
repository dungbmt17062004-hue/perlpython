import React, { useEffect, useState } from 'react';

interface SidebarProps {
  selectedSubject: string | null;
  setSelectedSubject: (subject: string | null) => void;
}

const Sidebar: React.FC<SidebarProps> = ({ selectedSubject, setSelectedSubject }) => {
  const [subjects, setSubjects] = useState<string[]>([]);
  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch('/api/subjects/');
        if (res.ok) {
          const data = await res.json();
          setSubjects(data.map((s: any) => s.name));
        } else {
          // Fallback mặc định cho sách về an ninh mạng (tấn công & phòng thủ)
          setSubjects([
            'Tổng quan an ninh mạng',
            'Mạng máy tính & giao thức',
            'Tấn công web (Web Pentest)',
            'Khai thác lỗ hổng (Exploit)',
            'Malware & Reverse Engineering',
            'Phòng thủ hệ thống (Blue Team)',
            'SOC & SIEM',
            'Cryptography ứng dụng',
          ]);
        }
      } catch {
        // Fallback khi API lỗi
        setSubjects([
          'Phòng thủ mạng',
          'Tấn công mạng',
          'Phòng thủ hệ thống (Blue Team)',
          '',
        ]);
      }
    };
    load();
  }, []);

  return (
    <aside className="w-full lg:w-64 bg-white p-6 rounded-lg shadow-md">
      <h3 className="text-xl font-bold text-gray-800 mb-4">Môn học</h3>
      <ul>
        <li className="mb-2">
          <button
            onClick={() => setSelectedSubject(null)}
            className={`w-full text-left px-4 py-2 rounded-md text-gray-700 transition-colors duration-200 ${
              selectedSubject === null ? 'bg-[#1e40af] text-white' : 'hover:bg-sky-100'
            }`}
          >
            Tất cả
          </button>
        </li>
        {subjects.map((subject) => (
          <li key={subject} className="mb-2">
            <button
              onClick={() => setSelectedSubject(subject)}
              className={`w-full text-left px-4 py-2 rounded-md text-gray-700 transition-colors duration-200 ${
                selectedSubject === subject ? 'bg-[#1e40af] text-white' : 'hover:bg-sky-100'
              }`}
            >
              {subject}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
};

export default Sidebar;
