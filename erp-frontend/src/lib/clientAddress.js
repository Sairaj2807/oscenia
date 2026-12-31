// The billing address printed as BILL TO. Documents carry the client's name; the address is read from
// the client record (CRM), so it is entered once and every quotation and invoice for that client uses it.
export function addressOf(clients, name) {
  const c = (clients || []).find((x) => x.name === name)
  return (c?.address || '').trim()
}