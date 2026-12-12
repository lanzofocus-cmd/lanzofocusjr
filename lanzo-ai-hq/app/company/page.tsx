"use client";
import { useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, Card, Field, PageHeader, inputCls } from "@/components/ui/primitives";

export default function Company() {
  const snap = useHQ((s) => s.snap);
  const [dep, setDep] = useState({ name: "", description: "", color: "#60a5fa" });
  const [emp, setEmp] = useState({ name: "", title: "", department_id: "", personality: "", responsibilities: "", color: "#60a5fa" });
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Company management" subtitle="Grow the organisation: add departments and employees. New employees get a desk in their department and the minimal tool set; widen it from their profile (requires approval)." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Departments">
          <ul className="space-y-2">
            {snap.departments.map((d) => (
              <li key={d.id} className="flex items-center gap-3 rounded-lg bg-white/[0.03] px-3 py-2">
                <span className="h-3 w-3 rounded" style={{ background: d.color }} />
                <span className="flex-1 text-sm text-slate-200">{d.name}<span className="block text-xs text-slate-500">{d.description}</span></span>
                <span className="text-xs text-slate-400">{snap.agents.filter((a) => a.department_id === d.id).length} staff</span>
              </li>
            ))}
          </ul>
          <form className="mt-5 space-y-3 border-t border-white/5 pt-5" onSubmit={async (e) => { e.preventDefault(); if (await api("/api/departments", "POST", dep, "Department created")) setDep({ name: "", description: "", color: "#60a5fa" }); }}>
            <div className="grid grid-cols-[1fr_70px] gap-3">
              <Field label="New department"><input required className={inputCls} maxLength={60} value={dep.name} onChange={(e) => setDep({ ...dep, name: e.target.value })} placeholder="e.g. Partnerships" /></Field>
              <Field label="Colour"><input type="color" className="h-[38px] w-full rounded-lg bg-transparent" value={dep.color} onChange={(e) => setDep({ ...dep, color: e.target.value })} /></Field>
            </div>
            <Field label="Description"><input className={inputCls} maxLength={300} value={dep.description} onChange={(e) => setDep({ ...dep, description: e.target.value })} /></Field>
            <Button>Add department</Button>
          </form>
        </Card>
        <Card title="Hire an employee">
          <form className="space-y-3" onSubmit={async (e) => {
            e.preventDefault();
            const body = { ...emp, department_id: emp.department_id || snap.departments[0].id, responsibilities: emp.responsibilities.split("\n").map((s) => s.trim()).filter(Boolean) };
            if (await api("/api/agents", "POST", body, "Employee added")) setEmp({ name: "", title: "", department_id: "", personality: "", responsibilities: "", color: "#60a5fa" });
          }}>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Name"><input required className={inputCls} maxLength={60} value={emp.name} onChange={(e) => setEmp({ ...emp, name: e.target.value })} /></Field>
              <Field label="Job title"><input required className={inputCls} maxLength={80} value={emp.title} onChange={(e) => setEmp({ ...emp, title: e.target.value })} /></Field>
            </div>
            <div className="grid grid-cols-[1fr_70px] gap-3">
              <Field label="Department">
                <select className={inputCls} value={emp.department_id} onChange={(e) => setEmp({ ...emp, department_id: e.target.value })}>
                  {snap.departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </Field>
              <Field label="Colour"><input type="color" className="h-[38px] w-full rounded-lg bg-transparent" value={emp.color} onChange={(e) => setEmp({ ...emp, color: e.target.value })} /></Field>
            </div>
            <Field label="Personality"><input className={inputCls} maxLength={500} value={emp.personality} onChange={(e) => setEmp({ ...emp, personality: e.target.value })} /></Field>
            <Field label="Responsibilities" hint="One per line"><textarea rows={4} className={inputCls} value={emp.responsibilities} onChange={(e) => setEmp({ ...emp, responsibilities: e.target.value })} /></Field>
            <Button>Add employee</Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
