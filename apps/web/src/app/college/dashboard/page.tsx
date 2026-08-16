"use client";
import { LayoutShell } from "@/components/layout-shell";
import { useAuth, fetchWithAuth } from "@/lib/api";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";

export default function CollegeDashboard() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [students, setStudents] = useState<any[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
      } else if (user.role !== "college_admin" && user.role !== "super_admin") {
        setError("Access Denied: You do not have permission to view this page.");
      } else {
        loadStudents();
      }
    }
  }, [user, loading, router]);

  const loadStudents = async () => {
    try {
      const res = await fetchWithAuth("/college/students");
      if (!res.ok) throw new Error("Failed to fetch students");
      const data = await res.json();
      setStudents(data);
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) return <LayoutShell><div className="p-10">Loading...</div></LayoutShell>;

  return (
    <LayoutShell>
      <div className="container py-10">
        <h1 className="text-3xl font-bold mb-6">College Admin Dashboard</h1>
        {error ? (
          <div className="text-destructive font-bold">{error}</div>
        ) : (
          <div>
            <h2 className="text-xl font-semibold mb-4">Student Roster</h2>
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full text-left">
                <thead className="bg-muted">
                  <tr>
                    <th className="p-3">ID</th>
                    <th className="p-3">Name</th>
                    <th className="p-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {students.map(s => (
                    <tr key={s.id} className="border-t">
                      <td className="p-3">{s.id}</td>
                      <td className="p-3">{s.name}</td>
                      <td className="p-3">{s.status}</td>
                    </tr>
                  ))}
                  {students.length === 0 && (
                    <tr>
                      <td colSpan={3} className="p-3 text-center text-muted-foreground">No students found</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </LayoutShell>
  );
}
