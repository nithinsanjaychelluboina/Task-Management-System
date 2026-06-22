async function fetchTasks() {
  const status = document.getElementById('filter-status').value
  const sort = document.getElementById('sort-order').value
  const q = new URLSearchParams()
  if (status) q.set('status', status)
  q.set('sort', sort)

  const res = await fetch('/tasks?' + q.toString())
  const tasks = await res.json()
  const list = document.getElementById('tasks')
  list.innerHTML = ''

  tasks.forEach(t => {
    const li = document.createElement('li')
      li.className = 'task'
      li.innerHTML = `
        <div class="task-head">
          <strong class="task-title">${escapeHtml(t.title)}</strong>
          <span class="meta">${t.time || ''} ${t.created_at}</span>
        </div>
        <div class="task-body">${escapeHtml(t.description || '')}</div>
        <div class="task-actions">
          <select class="status-select">
            <option value="todo">To Do</option>
            <option value="in-progress">In Progress</option>
            <option value="done">Done</option>
          </select>
          <button class="edit">Edit</button>
          <button class="delete">Delete</button>
        </div>
      `

    const select = li.querySelector('.status-select')
    select.value = t.status || 'todo'

    select.addEventListener('change', async () => {
      await fetch('/tasks/' + t.id, {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({title: t.title, description: t.description, status: select.value, time: t.time})
      })
      fetchTasks()
    })

    li.querySelector('.delete').addEventListener('click', async () => {
      await fetch('/tasks/' + t.id, {method: 'DELETE'})
      fetchTasks()
    })

    // Edit flow: open editable title/description, show Save/Cancel
    const editBtn = li.querySelector('.edit')
    editBtn.addEventListener('click', () => {
      const titleEl = li.querySelector('.task-title')
      const bodyEl = li.querySelector('.task-body')

      const titleInput = document.createElement('input')
      titleInput.className = 'edit-title'
      titleInput.value = t.title || ''
      titleInput.style.flex = '1'

      const descInput = document.createElement('textarea')
      descInput.className = 'edit-desc'
      descInput.value = t.description || ''
      descInput.rows = 3
      descInput.style.width = '100%'

      const timeInput = document.createElement('input')
      timeInput.type = 'datetime-local'
      timeInput.className = 'edit-time'
      timeInput.style.width = '100%'
      // convert server time to datetime-local if possible
      if (t.time) {
        // handle formats like "YYYY-MM-DD HH:MM:SS" or ISO strings
        let v = t.time.replace(' ', 'T')
        if (v.length > 16) v = v.slice(0,16)
        timeInput.value = v
      } else {
        timeInput.value = ''
      }

      titleEl.replaceWith(titleInput)
      bodyEl.replaceWith(descInput)
      descInput.after(timeInput)

      editBtn.style.display = 'none'

      const saveBtn = document.createElement('button')
      saveBtn.textContent = 'Save'
      const cancelBtn = document.createElement('button')
      cancelBtn.textContent = 'Cancel'

      saveBtn.className = 'save'
      cancelBtn.className = 'cancel'

      const actions = li.querySelector('.task-actions')
      actions.insertBefore(saveBtn, actions.querySelector('.delete'))
      actions.insertBefore(cancelBtn, actions.querySelector('.delete'))

      saveBtn.addEventListener('click', async () => {
        const newTitle = titleInput.value
        const newDesc = descInput.value
        const newStatus = select.value
        const newTime = timeInput.value

        await fetch('/tasks/' + t.id, {
          method: 'PUT',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({title: newTitle, description: newDesc, status: newStatus, time: newTime})
        })
        fetchTasks()
      })

      cancelBtn.addEventListener('click', () => {
        fetchTasks()
      })
    })

    list.appendChild(li)
  })
}

function escapeHtml(s){
  return String(s)
    .replaceAll('&','&amp;')
    .replaceAll('<','&lt;')
    .replaceAll('>','&gt;')
    .replaceAll('"','&quot;')
    .replaceAll("'","&#39;")
}

document.getElementById('task-form').addEventListener('submit', async (e)=>{
  e.preventDefault()
  const title = document.getElementById('title').value
  const description = document.getElementById('description').value
  const time = document.getElementById('time').value
  const status = document.getElementById('status').value

  await fetch('/tasks', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({title, description, status, time})
  })

  document.getElementById('title').value = ''
  document.getElementById('description').value = ''
  document.getElementById('time').value = ''
  fetchTasks()
})

document.getElementById('filter-status').addEventListener('change', fetchTasks)
document.getElementById('sort-order').addEventListener('change', fetchTasks)

fetchTasks()
